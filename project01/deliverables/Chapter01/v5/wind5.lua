-- Chapter 1, EntryMap. Y3 native fire at the six original fire beds.
local api = GameAPI
local fires = {}
local spots = {
    {16, -23, 0.841, 1.25}, {20, -25, 1.093, 1.50},
    {24, -24, 0.773, 1.15}, {44, -31, 5.785, 1.02},
    {14, -31, 2.817, 1.20}, {26, -34, 4.955, 0.95}
}
local function report(s)
    api.print_to_dialog(3,'[Wind5] '..s)
end
local function ignite()
    local n = 0
    for i, v in ipairs(spots) do
        if not fires[i] then
            local ok, handle = pcall(function()
                return api.create_sfx_on_point(102268, Fix32Vec3(v[1],0,v[2]),
                    Fix32(i*43), Fix32(v[4]), Fix32(v[3]*100), Fix32(-1), false, false)
            end)
            if ok and handle then
                fires[i] = handle
            else
                report('effect '..i..' returned '..tostring(handle))
            end
        end
        if fires[i] then n = n+1 end
    end
    report('fire handles '..n..'/6')
end
local start = new_global_trigger(52779,'ChapterWind','ET_GAME_INIT',true)
function start.on_event()
    local ok, why = pcall(ignite)
    if not ok then report('init '..tostring(why)) end
end
return fires
