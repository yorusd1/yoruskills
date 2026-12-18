--!strict
-- Runs in Edit. A black room to film an effect in, through the same camera Unreal filmed it with. Everything of the place's own light is put
-- back by Stage:leave(). Each filmed moment carries its number as tiny squares in the picture's corner, so grab.py knows which one it has.
local RunService = game:GetService("RunService")
local Lighting = game:GetService("Lighting")

local Stage = {}
Stage.__index = Stage
local CELL, BITS = 4, 14
local PLAIN = { Ambient = Color3.new(), OutdoorAmbient = Color3.new(), Brightness = 0, EnvironmentDiffuseScale = 0, EnvironmentSpecularScale = 0,
	ExposureCompensation = 0, GlobalShadows = false, ColorShift_Top = Color3.new(), ColorShift_Bottom = Color3.new(), FogEnd = 100000 }

function Stage.new(parent: Instance, scale: number): any
	local self: any = setmetatable({ Scale = scale, Was = {}, Aside = {}, Parent = parent }, Stage)
	for name, value in PLAIN do
		self.Was[name] = (Lighting :: any)[name];
		(Lighting :: any)[name] = value
	end
	for _, thing in Lighting:GetChildren() do
		if thing:IsA("PostEffect") or thing:IsA("Atmosphere") or thing:IsA("Sky") or thing:IsA("Clouds") then
			table.insert(self.Aside, thing)
			thing.Parent = nil
		end
	end
	-- (a place with no bloom of its own still gets Roblox's own, on every light over 2: only a bloom of no strength switches it off)
	local off = Instance.new("BloomEffect")
	off.Name, off.Intensity, off.Size, off.Threshold = "N2RNoBloom", 0, 0, 4
	off.Parent = Lighting
	self.NoBloom = off
	local far = 900
	local room = Instance.new("Folder")
	room.Name, room.Parent = "Room", parent
	for _, way in { Vector3.xAxis, -Vector3.xAxis, Vector3.yAxis, -Vector3.yAxis, Vector3.zAxis, -Vector3.zAxis } do
		local wall = Instance.new("Part") :: any
		wall.Anchored, wall.CanCollide, wall.CanQuery, wall.CanTouch, wall.CastShadow, wall.Locked = true, false, false, false, false, true
		wall.Material, wall.Color = Enum.Material.Neon, Color3.new()
		wall.Size = Vector3.one * far * 2 - Vector3.new(math.abs(way.X), math.abs(way.Y), math.abs(way.Z)) * (far * 2 - 1)
		wall.CFrame = CFrame.new(way * far)
		wall.Parent = room
	end
	self.Room = room
	local core = game:GetService("CoreGui")
	local old = core:FindFirstChild("N2RMark")
	if old then
		old:Destroy()
	end
	self.Cube = core:FindFirstChild("ViewSelectorScreenGui")
	if self.Cube then
		self.Cube.Enabled = false
	end
	local gui = Instance.new("ScreenGui") :: any
	gui.Name, gui.IgnoreGuiInset, gui.DisplayOrder, gui.Enabled = "N2RMark", true, 1000, false
	self.Field = Instance.new("Frame")
	self.Field.BorderSizePixel, self.Field.Size, self.Field.BackgroundColor3, self.Field.Visible = 0, UDim2.fromScale(1, 1), Color3.new(1, 0, 1), false
	self.Field.Parent = gui
	self.Cells = {}
	for i = 1, BITS do
		local cell = Instance.new("Frame")
		cell.BorderSizePixel, cell.Size, cell.Position, cell.ZIndex = 0, UDim2.fromOffset(CELL, CELL), UDim2.fromOffset((i - 1) * CELL, 0), 2
		cell.BackgroundColor3 = if i == 1 then Color3.new(1, 1, 1) else Color3.new()
		cell.Parent = gui
		self.Cells[i] = cell
	end
	gui.Parent = core
	self.Mark = gui
	return self
end

function Stage.leave(self: any)
	self.NoBloom:Destroy()
	self.Mark:Destroy()
	self.Room:Destroy()
	if self.Cube then
		self.Cube.Enabled = true
	end
	for name, value in self.Was do
		(Lighting :: any)[name] = value
	end
	for _, thing in self.Aside do
		thing.Parent = Lighting
	end
	local camera = workspace.CurrentCamera
	camera.CameraType, camera.FieldOfView = Enum.CameraType.Custom, 70
end

-- Unreal's centimetres (x ahead, y right, z up) to studs
function Stage.at(self: any, x: number, y: number, z: number): Vector3
	return Vector3.new(y, z, -x) * self.Scale
end

-- shot: { tick, x, y, z, target x, y, z, fov across the picture }; aspect: the film's width over its height
function Stage.camera(self: any, shot: { number }, aspect: number): Vector3
	local camera = workspace.CurrentCamera
	local eye, aim = self:at(shot[2], shot[3], shot[4]), self:at(shot[5], shot[6], shot[7])
	camera.CameraType = Enum.CameraType.Scriptable
	camera.FieldOfView = math.deg(2 * math.atan(math.tan(math.rad(shot[8]) / 2) / aspect))
	camera.CFrame, camera.Focus = CFrame.lookAt(eye, aim), CFrame.new(aim)
	return eye
end

function Stage.number(self: any, n: number)
	for i = 3, BITS do
		self.Cells[i].BackgroundColor3 = if bit32.extract(n, i - 3) == 1 then Color3.new(1, 1, 1) else Color3.new()
	end
end

-- Fills the view with one colour for a moment (grab.py finds the view in the window by it), then shows every moment until it has been drawn
-- `hold` times.
function Stage.film(self: any, run: any, shots: { { number } }, aspect: number, hold: number?)
	self:camera(shots[1], aspect)
	self:number(4095)
	self.Mark.Enabled, self.Field.Visible = true, true
	task.wait(1)
	self.Field.Visible = false
	for n, shot in shots do
		local eye = self:camera(shot, aspect)
		run:show(shot[1], eye)
		self:number(n - 1)
		for _ = 1, hold or 4 do
			RunService.Heartbeat:Wait()
		end
	end
	self:number(4095)
	run:show(nil)
	task.wait(0.5) -- (long enough for grab.py to see that it is over)
end

return Stage
