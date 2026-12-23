-- ModuleScript. require(module)() captures a fresh Studio classic block rig.
-- Pass a clean, unposed Rig Generator block R15 Model to measure it instead.
local Players = game:GetService("Players")

-- Child, parent, standard joint name. Frames and dimensions come from Studio.
local chain = {
    {"LowerTorso","HumanoidRootPart","Root"}, {"UpperTorso","LowerTorso","Waist"},
    {"Head","UpperTorso","Neck"},
}
for _, side in {"Left","Right"} do
    for _, link in {
        {"UpperArm","UpperTorso","Shoulder"}, {"LowerArm",side.."UpperArm","Elbow"},
        {"Hand",side.."LowerArm","Wrist"}, {"UpperLeg","LowerTorso","Hip"},
        {"LowerLeg",side.."UpperLeg","Knee"}, {"Foot",side.."LowerLeg","Ankle"},
    } do
        table.insert(chain, {side..link[1], link[2], side..link[3]})
    end
end

local function frame(cf)
    return {cf:GetComponents()}
end

local function vector(v)
    return {v.X,v.Y,v.Z}
end

local function attachmentEnd(attachment)
    if not attachment then return nil end
    local part = attachment:FindFirstAncestorWhichIsA("BasePart")
    if part then return part, part.CFrame:ToObjectSpace(attachment.WorldCFrame) end
    return nil
end

local function readRig(rig, source)
    local humanoid = rig:FindFirstChildOfClass("Humanoid")
    assert(humanoid and humanoid.RigType == Enum.HumanoidRigType.R15, "A stock R15 rig is required")
    local function part(name)
        local item = rig:FindFirstChild(name)
        assert(item and item:IsA("BasePart"), "Missing body part "..name)
        return item
    end
    local root = part("HumanoidRootPart")
    local rootInverse = root.CFrame:Inverse()
    local soleY = math.huge
    for _, side in {"LeftFoot","RightFoot"} do
        local foot = part(side)
        local relative = rootInverse * foot.CFrame
        for _, x in {-.5,.5} do for _, y in {-.5,.5} do for _, z in {-.5,.5} do
            local corner = relative * Vector3.new(x*foot.Size.X,y*foot.Size.Y,z*foot.Size.Z)
            soleY = math.min(soleY,corner.Y)
        end end end
    end
    local floorInverse = CFrame.new(0,-soleY,0) * rootInverse
    local result = {
        schema_version=1, source=source, engine_version=version(), units="stud",
        basis="Roblox coordinates; +Y up, -Z forward. CFrame = xyz then row-major 3x3.",
        root_height_above_floor=-soleY, hip_height=humanoid.HipHeight, parts={}, scales={},
    }
    for _, key in {"BodyTypeScale","BodyProportionScale","BodyHeightScale","BodyWidthScale","BodyDepthScale","HeadScale"} do
        local value = humanoid:FindFirstChild(key)
        if value and value:IsA("NumberValue") then result.scales[key] = value.Value end
    end

    local names = {"HumanoidRootPart"}
    for _, link in chain do table.insert(names,link[1]) end
    for _, name in names do
        local p = part(name)
        local record = {
            size=vector(p.Size), root_cf=frame(rootInverse * p.CFrame),
            floor_cf=frame(floorInverse * p.CFrame), attachments={}, class=p.ClassName,
        }
        for _, a in p:GetChildren() do
            if a:IsA("Attachment") and not a:IsA("Bone") then record.attachments[a.Name]=frame(a.CFrame) end
        end
        if p:IsA("MeshPart") then
            record.mesh_id = p.MeshId
            record.mesh_size = vector(p.MeshSize)
        end
        result.parts[name] = record
    end

    local byName = {}
    for _, obj in rig:GetDescendants() do
        if obj:IsA("Motor6D") or obj.ClassName == "AnimationConstraint" then
            local group = byName[obj.Name] or {}
            table.insert(group,obj)
            byName[obj.Name] = group
        end
    end
    for _, link in chain do
        local child,parent,joint = part(link[1]),part(link[2]),link[3]
        local c0,c1,kind
        for _, obj in byName[joint] or {} do
            local p0,p1,f0,f1
            if obj:IsA("Motor6D") then
                p0,p1,f0,f1 = obj.Part0,obj.Part1,obj.C0,obj.C1
            else
                p0,f0 = attachmentEnd(obj.Attachment0)
                p1,f1 = attachmentEnd(obj.Attachment1)
            end
            if p0==parent and p1==child then c0,c1=f0,f1
            elseif p0==child and p1==parent then c0,c1=f1,f0 end
            if c0 then kind=obj.ClassName; break end
        end
        if not c0 then
            local socket = joint.."RigAttachment"
            local a,b = parent:FindFirstChild(socket),child:FindFirstChild(socket)
            assert(a and a:IsA("Attachment") and b and b:IsA("Attachment"), "Missing joint or socket pair for "..joint)
            c0,c1,kind = a.CFrame,b.CFrame,"RigAttachment pair"
        end
        local pivot = parent.CFrame*c0
        local residual = pivot:ToObjectSpace(child.CFrame*c1)
        local _, angle = residual:ToAxisAngle()
        assert(residual.Position.Magnitude < .005 and math.abs(angle) < .01, joint.." is posed or its bind frames disagree")
        result.parts[child.Name].joint = {
            name=joint,parent=parent.Name,child=child.Name,class=kind,c0=frame(c0),c1=frame(c1),
            root_pivot=frame(rootInverse*pivot),floor_pivot=frame(floorInverse*pivot),
        }
    end
    return result
end

return function(suppliedRig)
    if suppliedRig then return readRig(suppliedRig,"caller-supplied reference") end
    local description = Instance.new("HumanoidDescription")
    description.BodyTypeScale, description.ProportionScale = 0, 0
    description.HeightScale, description.WidthScale, description.DepthScale, description.HeadScale = 1,1,1,1
    local rig
    local ok, result = xpcall(function()
        rig = Players:CreateHumanoidModelFromDescriptionAsync(description, Enum.HumanoidRigType.R15)
        return readRig(rig,"Studio HumanoidDescription, classic block, unit scale")
    end, debug.traceback)
    if rig then rig:Destroy() end
    description:Destroy()
    if not ok then error(result,0) end
    return result
end
