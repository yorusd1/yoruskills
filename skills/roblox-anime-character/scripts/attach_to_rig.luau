--[[
Hangs an exported character on a Roblox rig. export.py writes a copy of this file next to the FBX with the character's own table filled in: use that copy.

1. In Studio, insert a plain block rig with the Rig Builder (Avatar tab), R15 or R6, whichever the character was made for.
2. Import the .fbx with the 3D Importer. Leave merging off: the import is a model with one MeshPart a piece.
3. Select the rig and the imported model together, paste this whole text into the command bar (View > Command Bar) and press Enter.

Every piece is put on the body part before the two underscores in its name and welded there, without weight and without collisions.
The rig's own parts are hidden where the character brings a body part of its own. Ctrl+Z takes everything back.
]]
local PIECES = {}
local HIDE = "covered" --[[ "covered": the rig's parts that the character replaces; "all"; "none" ]]

--[[ where every joint of a resting body lies, from the middle of the root part: x to its right, y up, z to its back ]]
local JOINTS = {
	LowerTorso = {"Root", 0, -1, 0}, UpperTorso = {"Waist", 0, -0.6, 0}, Head = {"Neck", 0, 1.049, 0},
	RightUpperArm = {"RightShoulder", 1, 0.79, 0}, RightLowerArm = {"RightElbow", 1.5, 0.014, 0}, RightHand = {"RightWrist", 1.5, -0.756, 0},
	LeftUpperArm = {"LeftShoulder", -1, 0.79, 0}, LeftLowerArm = {"LeftElbow", -1.5, 0.014, 0}, LeftHand = {"LeftWrist", -1.5, -0.756, 0},
	RightUpperLeg = {"RightHip", 0.5, -1, 0}, RightLowerLeg = {"RightKnee", 0.5, -1.87, 0}, RightFoot = {"RightAnkle", 0.5, -2.797, 0},
	LeftUpperLeg = {"LeftHip", -0.5, -1, 0}, LeftLowerLeg = {"LeftKnee", -0.5, -1.87, 0}, LeftFoot = {"LeftAnkle", -0.5, -2.797, 0},
	Torso = {"RootJoint", 0, 0, 0}, ["Right Arm"] = {"Right Shoulder", 1, 0.5, 0}, ["Left Arm"] = {"Left Shoulder", -1, 0.5, 0},
	["Right Leg"] = {"Right Hip", 1, -1, 0}, ["Left Leg"] = {"Left Hip", -1, -1, 0},
}

local rig, import
for _, thing in game:GetService("Selection"):Get() do
	if thing:FindFirstChildOfClass("Humanoid") then
		rig = thing
	else
		import = thing
	end
end
assert(next(PIECES), "This is the empty pattern: use the attach_to_rig.luau that export.py wrote next to the FBX.")
assert(rig and import, "Select two things: the rig (a model with a Humanoid) and the imported model.")

--[[ the imported pieces that are in the table ]]
local found, missing = {}, 0
local all = import:GetDescendants()
table.insert(all, import)
for _, d in all do
	if d:IsA("MeshPart") and PIECES[d.Name] then
		local p = PIECES[d.Name]
		table.insert(found, {mesh = d, at = Vector3.new(p[1], p[2], p[3]), colour = Color3.fromRGB(p[4], p[5], p[6]), picture = p[7] == 1, part = string.split(d.Name, "__")[1]})
	end
end
for _ in PIECES do
	missing += 1
end
missing -= #found
assert(#found > 0, "None of the imported meshes has a name from this character's table. Is it the right FBX, and was merging off?")

--[[ how the import lies: moved, turned or scaled against the body it was made on ]]
local a, b, reachA, reachB = Vector3.zero, Vector3.zero, 0, 0
for _, p in found do
	a += p.mesh.Position / #found
	b += p.at / #found
end
for _, p in found do
	reachA += (p.mesh.Position - a).Magnitude
	reachB += (p.at - b).Magnitude
end
local scale = if reachA > 1e-4 then reachB / reachA else 1
local spin, least = CFrame.identity, math.huge
for x = 0, 3 do
	for y = 0, 3 do
		for z = 0, 3 do
			local r = CFrame.Angles(math.rad(90 * x), math.rad(90 * y), math.rad(90 * z))
			local off = 0
			for _, p in found do
				off += (r * ((p.mesh.Position - a) * scale) - (p.at - b)).Magnitude
			end
			if off < least - 1e-3 then
				spin, least = r, off
			end
		end
	end
end
if least / #found > 0.05 then
	warn("The import does not lie as it was exported (" .. string.format("%.2f", least / #found) .. " studs off). Import the FBX again without changing or moving single pieces.")
end

--[[ where a rig's part has its joint, in its own space ]]
local function jointOf(part, name)
	local at = part:FindFirstChild(name .. "RigAttachment")
	if at and at:IsA("Attachment") then
		return at.Position
	end
	for _, m in rig:GetDescendants() do
		if m:IsA("Motor6D") and m.Part1 == part then
			return m.C1.Position
		end
	end
	return nil
end

local history = game:GetService("ChangeHistoryService")
history:SetWaypoint("before attach_to_rig")
local folder = Instance.new("Folder")
folder.Name = "Character"
local done, bare, own = 0, {}, {}
for _, p in found do
	local part, joint = rig:FindFirstChild(p.part), JOINTS[p.part]
	local place = part and part:IsA("BasePart") and joint and jointOf(part, joint[1])
	if place then
		local m = p.mesh
		local turn = spin * m.CFrame.Rotation
		m.Anchored, m.CanCollide, m.CanTouch, m.CanQuery, m.Massless = false, false, false, false, true
		m.Size *= scale
		m.CFrame = part.CFrame * CFrame.new(place + p.at - Vector3.new(joint[2], joint[3], joint[4])) * turn
		if not p.picture then
			m.Color = p.colour
		end
		local weld = Instance.new("WeldConstraint")
		weld.Part0, weld.Part1, weld.Parent = part, m, m
		m.Parent = folder
		done += 1
		if m.Name == p.part then
			own[p.part] = true
		end
	else
		bare[p.part] = true
	end
end
folder.Parent = rig
if import.Parent and not import:IsA("BasePart") and not import:FindFirstChildWhichIsA("BasePart", true) then
	import.Parent = nil
end
for name in JOINTS do
	local part = rig:FindFirstChild(name)
	if part and part:IsA("BasePart") and (HIDE == "all" or HIDE == "covered" and own[name]) then
		part.Transparency = 1
		for _, d in part:GetChildren() do
			if d:IsA("Decal") then
				d.Transparency = 1
			end
		end
	end
end
history:SetWaypoint("after attach_to_rig")
for name in bare do
	warn("The rig has no part or no joint for " .. name .. ". Is it the right kind of rig (R15 or R6)?")
end
if missing > 0 then
	warn(missing .. " pieces of the table are not in the import.")
end
print("attach_to_rig: " .. done .. " pieces on " .. rig.Name .. string.format(", import scale %.3f", 1 / scale))
