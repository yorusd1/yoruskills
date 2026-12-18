--!strict
-- Plays an effect that was taken out of Niagara layer by layer. Every layer is still its own thing in its own place in the world: real
-- meshes, one set for each frame, and cards that turn the way the sprites did. Put this module and a kit in ReplicatedStorage.
--
--   local Player = require(ReplicatedStorage.NiagaraKits.Player)
--   local kit = Player.kit(ReplicatedStorage.NiagaraKits.Blast)       read a kit (once)
--   local run = Player.new(kit)                                       one copy, built and hidden: keep it, use it again and again
--   run:warm()                                                        loads its pictures and draws them once, unseen (yields)
--   run:place(CFrame.new(0, 0, 0))                                    where it happens: the system's own zero point, facing -Z
--   run:play()                                                        once. run:play({ Loop = true }), { Speed = 1.5 }, { Done = fn }
--   run:play({ Loop = { 29, 83 } })  then  run:play({ From = 84 })    a held effect: in, round and round, and its ending when let go
--   run:tint(Color3.new(1, 0.6, 0.3))                                 multiplies its colours (white is as it was made)
--   run:show(12)  /  run:stop()  /  run:destroy()                     stands still at one frame  /  hides  /  takes it away
-- Client only: what a player sees is drawn on that player's screen. The server only says when and where.
local RunService = game:GetService("RunService")
local HttpService = game:GetService("HttpService")
local Lighting = game:GetService("Lighting")
local ContentProvider = game:GetService("ContentProvider")

local Player = {}
Player.__index = Player

export type Kit = { Folder: Instance, Data: any, Pictures: { [string]: any } }
export type Options = { Loop: (boolean | { number })?, From: number?, Speed: number?, Done: (() -> ())?, Follow: (() -> CFrame)? }

local HIDE = 1

-- `pictures` is only for a preview in Edit: the pages as Content, by name
function Player.kit(folder: Instance, pictures: { [string]: any }?): Kit
	local text, n = "", 1
	while folder:FindFirstChild("Data" .. n) do
		text ..= (folder:FindFirstChild("Data" .. n) :: StringValue).Value
		n += 1
	end
	local list: { [string]: any } = pictures or {}
	local pages = folder:FindFirstChild("Pictures")
	if pages and not pictures then
		for _, value in pages:GetChildren() do
			list[value.Name] = (value :: StringValue).Value
		end
	end
	return { Folder = folder, Data = HttpService:JSONDecode(text), Pictures = list }
end

local function still(part: any)
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch, part.CastShadow, part.Locked = true, false, false, false, false, true
end

local function screen(class: string, parent: Instance, bright: number, picture: any, tile: any): any
	local gui = Instance.new(class) :: any
	gui.LightInfluence, gui.Brightness, gui.ResetOnSpawn, gui.Enabled, gui.ClipsDescendants, gui.Active = 0, bright, false, false, false, false
	local image = Instance.new("ImageLabel") :: any
	image.BackgroundTransparency, image.BorderSizePixel, image.Size = 1, 0, UDim2.fromScale(1, 1)
	image.ImageRectSize = Vector2.new(tile[1], tile[2])
	if typeof(picture) == "Content" then
		image.ImageContent = picture
	else
		image.Image = picture
	end
	image.Parent = gui
	gui.Parent = parent
	return { Gui = gui, Image = image }
end

-- `bright`: 1 is as it was in Unreal. The place's own exposure is taken back out, so the effect looks the same in a place that uses it.
function Player.new(kit: Kit, parent: Instance?, bright: number?): any
	local data = kit.Data
	local gain = (bright or 1) * 2 ^ -Lighting.ExposureCompensation
	local self: any = setmetatable({ Kit = kit, At = CFrame.identity, Meshes = {}, Cards = {}, Shown = {}, Fps = data.fps, Frames = data.frames,
		Tint = Color3.new(1, 1, 1) }, Player)
	local model = Instance.new("Folder")
	model.Name = data.name
	self.Model = model
	local meshes = kit.Folder:FindFirstChild("Meshes") :: Instance
	local shade = math.sqrt(data.most * gain / 256)
	self.Shade = shade
	for _, layer in data.layers do
		if layer.kind == "mesh" then
			for _, frame in layer.frames do
				local list = self.Meshes[frame.f] or {}
				self.Meshes[frame.f] = list
				for _, part in frame.parts do
					local p = (meshes:FindFirstChild(part.mesh) :: any):Clone()
					p.LocalTransparencyModifier = HIDE
					local look = p:FindFirstChildOfClass("SurfaceAppearance") :: any
					if look then
						look.Color = Color3.new(shade, shade, shade)
					end
					p.Parent = model
					table.insert(list, { Part = p, At = CFrame.new(part.at[1], part.at[2], part.at[3]), Now = nil, Look = look })
				end
			end
		end
	end
	local base = Instance.new("Part") :: any
	still(base)
	base.Name, base.Transparency, base.Size = "Base", 1, Vector3.one * 0.05
	base.Parent = model
	self.Base = base
	-- the cards. One never changes its page (a label that does stays empty for some frames): each page has as many as it ever needs at once
	for _, layer in data.layers do
		if layer.kind ~= "mesh" then
			local pools, rows = {}, {}
			for _, frame in layer.frames do
				local need: { [number]: number } = {}
				for _, r in frame.rows do
					need[r[1]] = (need[r[1]] or 0) + 1
				end
				for page, n in need do
					local pool = pools[page] or {}
					pools[page] = pool
					while #pool < n do
						local picture = kit.Pictures[string.format("%s%02d", layer.stem, page)]
						local holder = base
						if layer.kind == "axis" then
							holder = Instance.new("Part") :: any
							still(holder)
							holder.Name, holder.Transparency, holder.Size = "Card", 1, Vector3.one * 0.05
							holder.Parent = model
						end
						local card = screen(if layer.kind == "axis" then "SurfaceGui" else "BillboardGui", holder, data.most * gain, picture, layer.tile)
						card.Gui.Name = layer.name
						if layer.kind == "axis" then
							card.Part = holder
							card.Gui.Face, card.Gui.SizingMode, card.Gui.CanvasSize = Enum.NormalId.Back, Enum.SurfaceGuiSizingMode.FixedSize, Vector2.new(256, 256)
						else
							card.Gui.MaxDistance = 3000
						end
						table.insert(pool, card)
					end
				end
				rows[frame.f] = frame.rows
			end
			table.insert(self.Cards, { Axis = layer.kind == "axis", Pools = pools, Rows = rows })
		end
	end
	model.Parent = parent or workspace
	return self
end

-- A surface's own colour multiplies its light twice (as a texel does), a card's once: so the root of the tint goes on the surfaces.
function Player.tint(self: any, colour: Color3)
	self.Tint = colour
	local s = self.Shade
	local on = Color3.new(s * math.sqrt(colour.R), s * math.sqrt(colour.G), s * math.sqrt(colour.B))
	for _, parts in self.Meshes do
		for _, p in parts do
			if p.Look then
				p.Look.Color = on
			end
		end
	end
end

function Player.place(self: any, at: CFrame)
	self.At, self.Base.CFrame = at, at
	for _, p in self.Shown do
		p.Part.CFrame = at * p.At
		p.Now = at
	end
end

-- `eye`: from where it is seen (the camera, unless said)
function Player.show(self: any, f: number?, eye: Vector3?)
	local every = self.Kit.Data.every or 1
	local at = if f then math.floor(f / every) * every else nil
	local was, now = self.Shown, (at and self.Meshes[at]) or {}
	if was ~= now then
		for _, p in now do
			if p.Now ~= self.At then
				p.Part.CFrame = self.At * p.At
				p.Now = self.At
			end
			p.Part.LocalTransparencyModifier = 0
		end
		for _, p in was do
			p.Part.LocalTransparencyModifier = HIDE
		end
		self.Shown = now
	end
	local from = eye or workspace.CurrentCamera.CFrame.Position
	local tint = self.Tint
	local origin = self.Base.Position
	for _, layer in self.Cards do
		local used: { [number]: number } = {}
		for _, r in (at and layer.Rows[at]) or {} do
			local page = r[1]
			local k = (used[page] or 0) + 1
			used[page] = k
			local card = layer.Pools[page][k]
			local where = self.At * Vector3.new(r[4], r[5], r[6])
			local to = from - where
			if r[14] ~= 0 and to.Magnitude > 0.01 then
				where += to.Unit * r[14]
			end
			card.Image.ImageRectOffset = Vector2.new(r[2], r[3])
			card.Image.ImageColor3, card.Image.ImageTransparency = Color3.new(r[10] * tint.R, r[11] * tint.G, r[12] * tint.B), 1 - r[13]
			if layer.Axis then
				-- its length lies along its own direction in the world; its width turns across the line to the eye
				local up = self.At:VectorToWorldSpace(Vector3.new(r[17], r[18], r[19]))
				local right = up:Cross(to)
				right = if right.Magnitude > 1e-4 then right.Unit else workspace.CurrentCamera.CFrame.RightVector
				local middle = where + right * r[15] + up * r[16]
				if r[9] ~= 0 then
					local a = math.rad(r[9])
					right, up = right * math.cos(a) - up * math.sin(a), up * math.cos(a) + right * math.sin(a)
				end
				card.Part.Size = Vector3.new(math.clamp(r[7], 0.05, 2000), math.clamp(r[8], 0.05, 2000), 0.05)
				card.Part.CFrame = CFrame.fromMatrix(middle, right, up)
			else
				card.Gui.StudsOffsetWorldSpace = where - origin
				card.Gui.StudsOffset = Vector3.new(r[15], r[16], 0)
				card.Gui.Size = UDim2.fromScale(r[7], r[8])
				card.Image.Rotation = r[9]
			end
			card.Gui.Enabled = true
		end
		for page, pool in layer.Pools do
			for k = (used[page] or 0) + 1, #pool do
				pool[k].Gui.Enabled = false
			end
		end
	end
end

function Player.play(self: any, options: Options?)
	self:stop()
	local o: any = options or {}
	local data, began = self.Kit.Data, os.clock()
	local first, last = 0, data.frames
	if type(o.Loop) == "table" then
		first, last = o.Loop[1], o.Loop[2] + 1 -- (it runs in from the start, then goes round between these two frames)
	end
	self.Link = RunService.PreRender:Connect(function()
		local f = (o.From or 0) + math.floor((os.clock() - began) * data.fps * (o.Speed or 1))
		if f >= last then
			if o.Loop then
				f = first + (f - first) % (last - first)
			else
				self:stop()
				if o.Done then
					o.Done()
				end
				return
			end
		end
		if o.Follow then
			self:place(o.Follow())
		end
		self:show(f)
	end)
end

function Player.stop(self: any)
	if self.Link then
		self.Link:Disconnect()
		self.Link = nil
	end
	self:show(nil)
end

-- The first time a picture or a mesh is drawn costs a moment, and a flash is over by then: loads everything, then draws each frame once as
-- good as unseen. Call it while a map loads. (In a place where nobody looks at the spot, put it in front of the camera first.)
function Player.warm(self: any)
	local list = {}
	for name, picture in self.Kit.Pictures do
		if type(picture) == "string" then
			local image = Instance.new("ImageLabel")
			image.Image, image.Name = picture, name
			table.insert(list, image)
		end
	end
	for _, part in self.Model:GetDescendants() do
		if part:IsA("MeshPart") then
			table.insert(list, part)
		end
	end
	pcall(function()
		ContentProvider:PreloadAsync(list)
	end)
	for _, parts in self.Meshes do
		for _, p in parts do
			p.Part.CFrame = self.At * p.At
			p.Now = self.At
			p.Part.LocalTransparencyModifier = 0.99
		end
		RunService.PreRender:Wait()
		RunService.PreRender:Wait()
		for _, p in parts do
			p.Part.LocalTransparencyModifier = HIDE
		end
	end
end

function Player.destroy(self: any)
	self:stop()
	self.Model:Destroy()
end

return Player
