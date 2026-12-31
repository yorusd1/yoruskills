# Drawings that live

One drawing that slides, scales or fades reads as a sticker. These are ways to give every rendered frame a silhouette of its own.

## Choose and crop

Use textures you own or can generate. Look for painted flames, wind and smoke with a few big hooked shapes and round bays between them. Cells of a sheet are often mostly empty, so crop each burning to the box it fills over **all** its pages. Otherwise a large card shows a crumb.

Place large pieces first, about a third of the length, then middle ones, then a few small ones. Let sizes differ by a factor of four. Lean them all one way, with the flow, and leave stretches of the edge quiet.

## Burn-out fields

Instead of opacity, store **when** a spot goes out. One picture then gives as many drawings as there are frames.

```sh
python scripts/burnout.py flame_pages.png field.png --grid 4 3 --preview field.jpg
python scripts/burnout.py one_flame.png field.png --root bottom --holes 0.55 --preview field.jpg
```

The first line reads the pages of a burning flame, the second makes a field from one still flame. It works for soft and for hard-edged pages. Import the result as linear data without block compression and keep its 16 bits, or the slope shows steps. Give the card the proportions the script prints. In the material, `T` runs from 0 to 1 over the life of the piece:

```hlsl
float f     = Texture2DSample(Field, FieldSampler, uv).r;
float heat  = f - T;                       // 0 at the border, high inside
float soft  = max(fwidth(f), 1e-4) * 1.5;
float cover = saturate(heat / soft);       // the one crisp edge
```

For a piece that also grows, add `--channels`: red is then the moment a spot goes out, green the moment it lights up, blue the light and shade painted on it. Multiply the cover by `saturate((T - Born) / soft)`, with `Born` from green. Keep empty texels clearly below zero after the subtraction, or a bare spot counts as border and draws a rim. Cut the last tenth of the life if only crumbs are left in it.

## One heat, all tones

Take border, color, pale and white from the same `heat`. They then lie inside one another and move together. Blend softly inside a tone and between two tones, stay crisp at the outside. Let a tongue run from hot at its foot to cooler at its tip.

Before setting emission, measure your own post process: at which value does a color still show as itself, and at which does it turn white? The answer differs by a factor of four between projects. With a mild bloom that left strong light alone these worked: border 1.1, color 2, pale 4 to 6, white 8 to 14. Where white set in at 2 already: color 1.3, pale 2.2, white 3.3. Keep white below about a quarter of the shape and give it structure. Put glow outside the shape. An additive layer over white washes the tones out.

## Loops for an edge that keeps burning

A burning edge needs about 24 pages at 40 a second. Each piece is born, grows, leans and is eaten within five to nine pages. Stagger the births so no two neighbours have the same age, and let pieces run over the end of the loop into its beginning. Take the page from the clock of the effect, never from the frame count. Start every instance on another page and mirror half of them.

Add a few single flames of their own clock along the edge, in space, not only on the strip. They break the outline from other angles.

## Fire that streams and never slides

A sheet of flames that scrolls is seen as a sheet after a few frames. Run the same flames in **two** streams, half a period apart, along the way the fire takes (in a fan out of one point for a blast, along the axis for a beam). Fade each stream in after its start and out before it has moved about a third of its length:

```hlsl
float a = frac(T / Period), b = frac(T / Period + 0.5);
float wa = 1 - abs(2 * a - 1);              // 0 at the jump, 1 in the middle
float field = lerp(Flame(uv - Way * b, SeedB), Flame(uv - Way * a, SeedA), wa);
```

Change the seed at every jump. Take the cut for border, color and white from the mixed field, not from two mixed pictures, or the edges go soft.

To make a break-up last longer, slow the clock of the large masses and leave the clock of the drawings inside them alone. Slowing both looks like slow motion.

## Check

Lay twelve consecutive frames in rows with `scripts/frames.py`. Could you put them in order by their shape alone? Look for one outline that only moves, two pieces that change in step, and steps like contour lines at the border.
