---require your logic here---
local ok_audio, audio_err = pcall(require, 'sanguo_audio_main')
if not ok_audio then print('[SanguoAudio] ' .. tostring(audio_err)) end
--[[
GameAPI.api_set_enable_detail_snapshot(true);
GameAPI.api_set_enable_timer_snapshot(true);
GameAPI.api_set_snapshot_traceback_level(true);
GameAPI.api_set_enable_eca_snapshot(true);
GameAPI.api_set_detail_snapshot_enable_tag(true);
GameAPI.add_detail_log(true);
]]
---resource block start---