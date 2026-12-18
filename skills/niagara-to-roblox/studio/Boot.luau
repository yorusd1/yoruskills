--!strict
-- Runs in Edit, started by the line n2r.py push prints: builds the pushed kit for looking at, and leaves it in shared.N2R:
--   shared.N2R.Run:play()                      plays it where it stands (at the place's zero point)
--   shared.N2R.Film("cast")                    films one of the review moves in the black room (n2r.py grab must be running)
--   shared.N2R.Publish({ Yes = true })         uploads it and makes the kit for a game (Publish.luau says more)
--   shared.N2R.Use()                           plays the uploaded kit here instead of the files
--   shared.N2R.Close()                         takes the preview away again
return function(text: (string) -> string, folder: string): string
	if shared.N2R then
		shared.N2R.Close()
	end
	local HttpService = game:GetService("HttpService")
	local home = Instance.new("Folder")
	home.Name, home.Archivable, home.Parent = "NiagaraPreview", false, workspace
	local function load(name: string): any
		local module = Instance.new("ModuleScript")
		module.Name, module.Source, module.Parent = name, text(folder .. name .. ".png"), home
		return (require :: any)(module)
	end
	local log, began = {}, os.clock()
	local Player, Kit, Stage, Publish = load("Player"), load("Kit"), load("Stage"), load("Publish")
	local extra, play = HttpService:JSONDecode(text(folder .. "moves.png")), ""
	for n = 0, extra.parts - 1 do
		play ..= text(folder .. "play" .. n .. ".png")
	end
	local data = HttpService:JSONDecode(play)
	local kit, pictures = Kit.make(folder, play, data, function(line)
		table.insert(log, string.format("%.1f s  %s", os.clock() - began, line))
	end)
	local run = Player.new(Player.kit(kit, pictures), home)
	local moves = extra.moves
	local N: any = { Player = Player, Kit = Kit, Stage = Stage, Run = run, Data = data, Pictures = pictures, Folder = kit, Home = home, Moves = moves, Text = text, Path = folder }
	function N.Publish(options: any?): string
		return Publish(N, options)
	end
	function N.Use(): string
		N.Run:destroy()
		N.Run = Player.new(Player.kit(game:GetService("ReplicatedStorage").NiagaraKits[data.name]), home)
		N.Run:warm()
		return "the uploaded kit is in place"
	end
	function N.Film(name: string, hold: number?)
		local move, run = moves[name], N.Run
		run:stop()
		local stage = Stage.new(home, data.scale)
		local ok, problem = pcall(function()
			run:place(CFrame.identity)
			for f = 0, data.frames - 1 do -- (once through first: a picture's first showing is late)
				stage:camera(move.shots[1], move.width / move.height)
				run:show(f)
				game:GetService("RunService").Heartbeat:Wait()
			end
			stage:film(run, move.shots, move.width / move.height, hold)
		end)
		stage:leave()
		return if ok then string.format("%s: %d moments shown", name, #move.shots) else tostring(problem)
	end
	function N.Close()
		N.Run:destroy()
		home:Destroy()
		shared.N2R = nil
	end
	shared.N2R = N
	table.insert(log, string.format("%.1f s  ready: shared.N2R.Run:play()", os.clock() - began))
	return table.concat(log, "\n")
end
