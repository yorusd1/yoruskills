--[[
	Makes a character blink: swaps the picture on its face for a moment, every few seconds.

	1. Upload face_calm.png and face_blink.png as images and put their two ids below.
	2. Put this into the character as a Script with RunContext set to Client (or as a LocalScript in StarterPlayerScripts, with CHARACTER set to the model).
	3. Play. The face mesh is the piece named Head, or whichever piece starts with "Head__face".

	It works with a picture in TextureID and with one in a SurfaceAppearance. A running game can't write a SurfaceAppearance's pictures,
	so for that case keep two of them in the mesh, named Calm and Blink: this script parents the one that is wanted.
]]

local CALM = "rbxassetid://0"
local BLINK = "rbxassetid://0"
local CHARACTER = script.Parent
local EVERY = NumberRange.new(2.8, 6.0) -- seconds between two blinks
local SHUT = 0.11 -- seconds the eyes stay closed
local TWICE = 0.18 -- how often he blinks twice in a row (0 to 1)

local ContentProvider = game:GetService("ContentProvider")

local function findFace(model: Instance): MeshPart?
	local fallback: MeshPart? = nil
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") then
			if string.sub(d.Name, 1, 10) == "Head__face" then
				return d
			elseif d.Name == "Head" and (d.TextureID ~= "" or d:FindFirstChildOfClass("SurfaceAppearance")) then
				fallback = d
			end
		end
	end
	return fallback
end

local face = findFace(CHARACTER)
if not face then
	warn("blink: no mesh named Head or Head__face with a picture in " .. CHARACTER:GetFullName())
	return
end

local calm, blink = face:FindFirstChild("Calm"), face:FindFirstChild("Blink")
local show: (closed: boolean) -> ()

if calm and blink and calm:IsA("SurfaceAppearance") and blink:IsA("SurfaceAppearance") then
	local store = Instance.new("Folder")
	store.Name = "OtherFace"
	store.Parent = script
	ContentProvider:PreloadAsync({ calm, blink })
	show = function(closed)
		calm.Parent = if closed then store else face
		blink.Parent = if closed then face else store
	end
else
	-- a hidden decal of each picture keeps both in memory, so no blink is a grey flash
	ContentProvider:PreloadAsync({ CALM, BLINK })
	show = function(closed)
		face.TextureID = if closed then BLINK else CALM
	end
end

show(false)
local random = Random.new()
while face.Parent do
	task.wait(random:NextNumber(EVERY.Min, EVERY.Max))
	for _ = 1, if random:NextNumber() < TWICE then 2 else 1 do
		show(true)
		task.wait(SHUT)
		show(false)
		task.wait(SHUT)
	end
end
