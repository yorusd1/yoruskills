--!strict
-- Runs in Edit, after the preview is up: uploads what the preview is made of and leaves a kit a game can use,
--   ReplicatedStorage.NiagaraKits.<Name>   beside the module that plays it, ReplicatedStorage.NiagaraKits.Player
-- It is started through shared.N2R.Publish(options) and gives back how far it got. Roblox takes only so many uploads a minute, so a kit needs
-- several minutes: call it again until it says it is done (what is sent is remembered in the place, also after Studio was closed).
--   Yes = true         needed: it says that whoever owns the account agreed to the uploads
--   Creator, Group     who owns the assets: a user id, or a group id with Group = true. Unless said, whoever is signed in
--   Name               what the assets are called, with a number behind (unless said, the effect's short name)
--   Seconds            how long this call may take (240)
local AssetService = game:GetService("AssetService")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local function child(parent: Instance, class: string, name: string): any
	local had = parent:FindFirstChild(name)
	if not had then
		local made = Instance.new(class)
		made.Name, made.Parent, had = name, parent, made
	end
	return had
end

-- almost white: a picture of one flat colour tends to be turned down by moderation
local function pale(): any
	local side, random = 64, Random.new(5)
	local image = AssetService:CreateEditableImage({ Size = Vector2.new(side, side) })
	local bytes = buffer.create(side * side * 4)
	for i = 0, side * side - 1 do
		local v = 250 + random:NextInteger(0, 5)
		for c = 0, 2 do
			buffer.writeu8(bytes, i * 4 + c, v)
		end
		buffer.writeu8(bytes, i * 4 + 3, 255)
	end
	image:WritePixelsBuffer(Vector2.zero, Vector2.new(side, side), bytes)
	return image
end

return function(N: any, options: any?): string
	local o: any = options or {}
	if not o.Yes then
		return "Nothing was sent. This uploads every picture and mesh of the kit to Roblox, as assets of the account that is signed in. Ask its "
			.. "owner first, look at the pages (they are what moderation sees), then call it with { Yes = true }."
	end
	local data, began, limit = N.Data, os.clock(), o.Seconds or 240
	local kits = child(ReplicatedStorage, "Folder", "NiagaraKits")
	local notes = child(kits, "StringValue", "Sent_" .. data.short)
	local sent = if notes.Value ~= "" then HttpService:JSONDecode(notes.Value) else {}
	if sent.Made ~= N.Path then
		sent = { Made = N.Path, Ids = {} } -- (another push of the effect: its pictures are others)
	end
	local ids = sent.Ids

	local jobs = { { Key = "pale", Type = Enum.AssetType.Image, Make = pale } }
	for name, content in N.Pictures do
		table.insert(jobs, { Key = name, Type = Enum.AssetType.Image, Make = function() return content.Object end })
	end
	for _, layer in data.layers do
		for _, frame in if layer.kind == "mesh" then layer.frames else {} do
			for _, part in frame.parts do
				table.insert(jobs, { Key = part.mesh, Type = Enum.AssetType.Mesh, Make = function()
					return AssetService:CreateEditableMeshAsync(Content.fromUri(N.Path .. part.mesh .. ".mesh"))
				end })
			end
		end
	end
	local function far(): number
		local n = 0
		for _, job in jobs do
			n += if ids[job.Key] then 1 else 0
		end
		return n
	end
	local tries = 0
	for number, job in jobs do
		while not ids[job.Key] do
			if os.clock() - began > limit then
				notes.Value = HttpService:JSONEncode(sent)
				return string.format("%d of %d sent. Call it again to go on.", far(), #jobs)
			end
			local thing = job.Make()
			local ask: any = { Name = string.format("%s %03d", o.Name or data.short, number), Description = "effect part", IsPackage = false }
			if o.Creator then
				ask.CreatorId, ask.CreatorType = o.Creator, if o.Group then Enum.AssetCreatorType.Group else Enum.AssetCreatorType.User
			end
			local ok, got = pcall(function()
				return (AssetService :: any):CreatePlatformContentAsync(thing, job.Type, ask)
			end)
			if job.Type == Enum.AssetType.Mesh or job.Key == "pale" then
				thing:Destroy()
			end
			if ok then
				ids[job.Key], tries = string.match(got.Uri, "^[^&]+"), 0
				if number % 10 == 0 then
					notes.Value = HttpService:JSONEncode(sent)
				end
			else
				notes.Value = HttpService:JSONEncode(sent)
				local code = if type(got) == "table" then got.Code else nil
				tries += 1
				if code == "RateLimited" then
					task.wait(math.min(got.RetryAfter or 60, math.max(limit - (os.clock() - began), 1)))
				elseif code == "UploadFailed" and got.Retryable and tries < 4 then
					task.wait(5)
				else
					return string.format("STOPPED at %s after %d of %d: %s. Nothing more was sent.", job.Key, far(), #jobs,
						if code then code .. ": " .. tostring(got.Message) else tostring(got))
				end
			end
		end
	end
	notes.Value = HttpService:JSONEncode(sent)

	-- everything is on Roblox: the kit
	local old = kits:FindFirstChild(data.name)
	if old then
		old:Destroy()
	end
	local kit = Instance.new("Folder")
	kit.Name = data.name
	for _, value in N.Folder:GetChildren() do
		if value:IsA("StringValue") then
			value:Clone().Parent = kit
		end
	end
	local pictures, meshes = child(kit, "Folder", "Pictures"), child(kit, "Folder", "Meshes")
	local blank = Content.fromUri(ids.pale)
	for _, layer in data.layers do
		if layer.kind == "mesh" then
			local looks = {}
			for page = 0, layer.pages - 1 do
				looks[page] = N.Kit.unlit(Content.fromUri(ids[string.format("%s%02d", layer.stem, page)]), data.most, blank)
			end
			for _, frame in layer.frames do
				for _, p in frame.parts do
					local part = AssetService:CreateMeshPartAsync(Content.fromUri(ids[p.mesh]),
						{ RenderFidelity = Enum.RenderFidelity.Precise, CollisionFidelity = Enum.CollisionFidelity.Box })
					N.Kit.dress(part, p.mesh, p.kind)
					looks[p.page]:Clone().Parent = part
					part.Parent = meshes
				end
			end
		else
			for page = 0, layer.pages - 1 do
				local name = string.format("%s%02d", layer.stem, page)
				child(pictures, "StringValue", name).Value = ids[name]
			end
		end
		task.wait()
	end
	kit.Parent = kits
	local player = child(kits, "ModuleScript", "Player")
	player.Source = N.Text(N.Path .. "Player.png")
	return string.format("DONE: %d assets. ReplicatedStorage.NiagaraKits.%s is ready; shared.N2R.Use() plays that one in the preview, to film and compare it.", #jobs, data.name)
end
