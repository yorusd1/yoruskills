"""Write a diffuse, matte copy of a painted glTF 2.0 binary avatar."""
import argparse
import json
from pathlib import Path
import struct


REMOVED_EXTENSIONS = {
    "KHR_materials_anisotropy", "KHR_materials_clearcoat", "KHR_materials_diffuse_transmission",
    "KHR_materials_dispersion", "KHR_materials_emissive_strength", "KHR_materials_iridescence",
    "KHR_materials_sheen", "KHR_materials_transmission", "KHR_materials_volume",
}


def extension_names(value):
    if isinstance(value, dict):
        yield from value.get("extensions", {})
        for child in value.values():
            yield from extension_names(child)
    elif isinstance(value, list):
        for child in value:
            yield from extension_names(child)


def matte_copy(data):
    if len(data) < 20:
        raise ValueError("Incomplete GLB header.")
    magic, version, size, json_size, tag = struct.unpack_from("<4sIII4s", data)
    if (magic, version, size, tag) != (b"glTF", 2, len(data), b"JSON"):
        raise ValueError("Expected a complete binary glTF 2.0 with a JSON header.")
    offset = 20 + json_size
    if offset > size or json_size % 4:
        raise ValueError("Invalid GLB JSON chunk size.")
    doc = json.loads(data[20:offset].decode("utf-8"))
    remaining = data[offset:]
    while offset < size:
        if offset + 8 > size:
            raise ValueError("Truncated GLB chunk header.")
        length, = struct.unpack_from("<I", data, offset)
        if length % 4 or offset + 8 + length > size:
            raise ValueError("Invalid GLB chunk length.")
        offset += 8 + length
    if doc.get("asset", {}).get("version") != "2.0" or not doc.get("materials"):
        raise ValueError("Expected a painted glTF 2.0 asset with materials.")
    # The helper produces a portable copy, which needs all linked artwork beside
    # it if any texture is external. Ask for packed input instead of breaking URLs.
    if any("uri" in item and not item["uri"].startswith("data:")
           for group in ("buffers", "images") for item in doc.get(group, [])):
        raise ValueError("Pack external buffers and images into the input GLB first.")
    for animation in doc.get("animations", []):
        for channel in animation.get("channels", []):
            target = channel.get("target", {}).get("extensions", {}).get("KHR_animation_pointer", {})
            if target.get("pointer", "").startswith("/materials/"):
                raise ValueError("This asset animates material parameters. Edit them in the source scene.")
    for material in doc["materials"]:
        extensions = material.setdefault("extensions", {})
        if "KHR_materials_pbrSpecularGlossiness" in extensions or "KHR_materials_unlit" in extensions:
            raise ValueError("Convert unlit or legacy specular/glossiness materials to painted metallic/roughness in the editor first.")
        pbr = material.setdefault("pbrMetallicRoughness", {})
        pbr.pop("metallicRoughnessTexture", None)
        pbr.update(roughnessFactor=1.0, metallicFactor=0.0)
        material.pop("emissiveTexture", None)
        material.pop("emissiveFactor", None)
        for name in REMOVED_EXTENSIONS:
            extensions.pop(name, None)
        extensions["KHR_materials_specular"] = {"specularFactor": 0.0}
        extensions["KHR_materials_ior"] = {"ior": 1.0}
    remaining_extensions = set(extension_names(doc))
    removed = REMOVED_EXTENSIONS - remaining_extensions
    doc["extensionsUsed"] = sorted((set(doc.get("extensionsUsed", [])) - removed)
                                   | {"KHR_materials_specular", "KHR_materials_ior"})
    required = [name for name in doc.get("extensionsRequired", []) if name not in removed]
    if required:
        doc["extensionsRequired"] = required
    else:
        doc.pop("extensionsRequired", None)
    header = json.dumps(doc, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    header += b" " * (-len(header) % 4)
    result = struct.pack("<4sIII4s", b"glTF", 2, 20 + len(header) + len(remaining), len(header), b"JSON")
    return result + header + remaining


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="A self-contained, painted GLB.")
    parser.add_argument("output", type=Path, help="A new file for the matte version.")
    args = parser.parse_args()
    try:
        updated = matte_copy(args.input.read_bytes())
        with args.output.open("xb") as target:
            target.write(updated)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Matte GLB: {error}\n")
    print(args.output)


if __name__ == "__main__":
    main()
