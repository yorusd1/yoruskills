--!strict
-- Runs in Edit. Makes a kit out of files in Studio's own content folder (n2r.py push puts them there): nothing is uploaded, nothing can be
-- saved with the place. It is for looking at and filming. Publish.luau makes the kit that goes into a game.
local AssetService = game:GetService("AssetService")

local Kit = {}

local function picture(path: string): any
	return AssetService:CreateEditableImageAsync(Content.fromUri(path))
end
Kit.picture = picture

local white: any = nil
local function plainWhite(): any
	if not white then
		local image = AssetService:CreateEditableImage({ Size = Vector2.new(4, 4) })
		image:WritePixelsBuffer(Vector2.zero, Vector2.new(4, 4), buffer.fromstring(string.rep(string.char(255), 64)))
		white = Content.fromObject(image)
	end
	return white
end

-- A surface with light of its own and nothing else: no lamp, sun or sky changes it. (A black metal as rough as can be, whose own light is
-- its picture: EmissiveStrength times its colour twice.)
function Kit.unlit(page: any, most: number, blank: any?): SurfaceAppearance
	local look = Instance.new("SurfaceAppearance") :: any
	local shade = math.sqrt(most / 256)
	look.AlphaMode = Enum.AlphaMode.Transparency
	look.ColorMapContent = page
	look.EmissiveMaskContent, look.MetalnessMapContent, look.RoughnessMapContent = blank or plainWhite(), blank or plainWhite(), blank or plainWhite()
	look.Color, look.EmissiveStrength = Color3.new(shade, shade, shade), 256
	return look
end

-- kind: 1 solid, 2 seen from both sides. A see-through surface needs a part that is a hair see-through itself: at 0 Studio breaks every
-- soft edge up into dots.
function Kit.dress(part: any, name: string, kind: number)
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow, part.Locked = true, false, false, false, false, true
	part.Color, part.Name, part.DoubleSided = Color3.new(), name, bit32.btest(kind, 2)
	part.Transparency = if bit32.btest(kind, 1) then 0 else 0.02
end

-- folder: "rbxasset://n2r/<push>/"
function Kit.make(folder: string, text: string, data: any, say: (string) -> ()): (Folder, { [string]: any })
	local kit, pictures = Instance.new("Folder"), {}
	kit.Name = data.name
	for n = 1, math.ceil(#text / 190000) do -- (a StringValue holds less than 200,000 characters)
		local value = Instance.new("StringValue")
		value.Name, value.Value = "Data" .. n, string.sub(text, (n - 1) * 190000 + 1, n * 190000)
		value.Parent = kit
	end
	local meshes = Instance.new("Folder")
	meshes.Name, meshes.Parent = "Meshes", kit
	for _, layer in data.layers do
		local looks, made = {}, 0
		for page = 0, layer.pages - 1 do
			local name = string.format("%s%02d", layer.stem, page)
			pictures[name] = Content.fromObject(picture(folder .. name .. ".png"))
			looks[page] = Kit.unlit(pictures[name], data.most)
		end
		if layer.kind == "mesh" then
			for _, frame in layer.frames do
				for _, p in frame.parts do
					local part = AssetService:CreateMeshPartAsync(Content.fromUri(folder .. p.mesh .. ".mesh"),
						{ RenderFidelity = Enum.RenderFidelity.Precise, CollisionFidelity = Enum.CollisionFidelity.Box })
					Kit.dress(part, p.mesh, p.kind)
					looks[p.page]:Clone().Parent = part
					part.Parent = meshes
					made += 1
				end
			end
		end
		say(string.format("%s: %d pages, %d meshes", layer.name, layer.pages, made))
		task.wait()
	end
	return kit, pictures
end

return Kit
