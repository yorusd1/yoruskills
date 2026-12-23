# Lessons from one painted R15 wardrobe

Three characters were fitted to the classic block R15 body with six-sided painted costumes, separately supplied heads and a few modeled pieces of clothing. Proportions, skin colors and the matte finish were checked in Roblox Studio. The numbers describe that build.

## 1. Establish the costume paint

A front-facing illustration holds too little information for the tops of the chest and arms, so early tests showed missing paint there. Dense fabric grain and hard outlines made the clothes look dirty. What worked was clean local color, broad hue-shifted shadows, a few soft transitions at corners, and tapered lines where muscle groups or cloth layers meet. Orange shifts toward warm red in the folds, cobalt toward violet, leaf green toward petrol green.

Ask for genuine top-down artwork for the chest and shoulders. One template put a 2:1 torso-top rectangle across the upper half and two square shoulder panels across the lower half. Fit each generated interior to its face and lock the outermost two texel rows and columns to the adjoining charts. Compare all twelve paired cube edges in their correct direction before applying the color ramps.

## 2. Preserve the head design

Hair, hairline and headwear need to be seen in relation to the forehead, ears and printed face. Generate the **complete head, hair and headwear together** on a rounded block form, then export separate front, facing-left, facing-right and back images at a common scale. Include the tips of the hairstyle in the crops. The face appears only on the views that show it.

Fit each jaw to the neck and keep the original head and hair scale. Look at the crown from above: one spiky hairstyle needed recessed planar patches beneath the locks, painted from a dark hair-shadow region. The top view showed 3,041 scalp-colored pixels before the repair and none after it.

## 3. Fit the modeled clothes and match skin

Trace raised pieces from marks already painted on the character: a rolled lapel, a folded sash and ties, glove cuffs, boot guards, a curved shoulder strap, belt hardware. Rounded lips, varying thickness and gently uneven edges give each piece a silhouette. Sample its painted panel so the 3D piece keeps the palette of the fabric beneath it. Trim hidden intersections and keep each piece attached to the body section that carries it during a bend.

Adjust facial skin locally against the same character's neck and arms. A correction that passed a neutral render still looked pink in Studio, so compare cheeks, forehead, chest and biceps under a fixed Studio camera. In that check the jaw-to-arm color difference (CIEDE2000) fell from 5.74 to 3.17 on one character and from 4.36 to 1.53 on another.

## 4. Replace the approximate body with the measured block rig

The first R15 version bent correctly but had a tall pelvis and narrow arms. A fresh Studio block R15 with body type and proportion scales at zero puts the waist joint at 2.40 studs above the floor, the neck at 4.00 and the upper arm at 1.00 stud across. The approximate body had them at 3.22, 4.49 and 0.84.

Use the stock meshes below the neck, including their beveled outlines and interlocking elbow and knee ends. Transfer the costume across the whole torso, each full arm and each full leg so a fold or stripe keeps its scale across a joint. Continue edge colors onto newly exposed joint caps, refit the garments to the new body and seat each head at the corrected neck.

In Studio, invisible R15 parts of the right size, the measured attachments and 15 Motor6Ds with the stock C0 and C1 frames carried the painted surfaces, clothing and heads through welds. All 14 below-neck mesh dimensions agreed within 0.000002 stud, and the garment audit measured zero cloth-to-body intersection volume in the rest pose.

## 5. Remove gloss in the final renderer

SmoothPlastic at zero Reflectance still caught bright white highlights on a cap, a shoulder and dark hair. With locally loaded files, a SurfaceAppearance trial with roughness and metalness maps displayed gray characters. Native Fabric kept the painted TextureContent and gave the cleanest result: every visible character MeshPart on Fabric with Reflectance at zero. In Blender and glTF use roughness 1, metallic 0 and zero specular contribution.

Inspect the unlit paint separately. It showed silver streaks painted into the dark hair, which were softened in the head atlas while facial ink, eyes and matched skin were protected. In the final comparison the brightness of the cap's glint above its nearby color fell from 91 to 9 on a 255-point scale, and a second camera angle confirmed the finish.
