# Changelog

| Version | Information|
| ----- | ---------- |
| 1.0.0 | Initial upload version |
| 1.0.1 | Change heart beat to reduce API calls |
| 1.1.0 | Add Heater (Power, read and set temperature) |
| 1.2.0 | Add Thermostats, T&H devices, Covers/Blinds, multi switches and optimization code (Thanks for the testers!) |
| 1.2.1 | Fixed value scaling problem and mode detection and some other stuff |
| 1.2.2 | Add Doorbel |
| 1.2.3 | Fix for incorrect 'temp_set' selection |
| 1.2.4 | Fix Heater function |
| 1.2.5 | Add 'Window check' and 'child lock' to Heater function |
| 1.2.6 | Add Power readings to Switch, repair Dimmer devices and Light detection v2 fixed |
| 1.2.7 | Add 'battery percentage' and 'battery_state' to battery power devices |
| 1.2.8 | Fix for filament lamps |
| 1.2.9 | Fix bug in video doorbell |
| 1.3.0 | Add On/Off for Fan |
| 1.3.1 | Change temperature scaling get value from tuya defined from function |
| 1.3.2 | Add kWh logging for switch with powerreader, fix failed login detection |
| 1.3.3 | Add on/off and other functions Siren |
| 1.3.4 | Changed local network detection to prevend 'thread seems to have ended unexpectedly' and speedup hardware detection |
| 1.3.5 | Add Fan's with lights |
| 1.3.6 | Add Smart IR T&H readouts not IR Devices to complex to recreate |
| 1.3.7 | Add 3 phase Power meter |
| 1.3.8 | Changed scaling for result |
| 1.3.9 | Add Gateway and CO2 Sensor |
| 1.4.0 | Add Ledstrip with deviating config |
| 1.4.1 | Add Doorsensor, Motionsensor with light and moddifed the subscription has expired detection |
| 1.4.2 | Add Tempsensor, Compatible with T&H standard and DP mode |
| 1.4.3 | Add Heatpump |
| 1.4.4 | Fix changed lights control |
| 1.4.5 | Add Zigbee Gateway (no reporting from device), Garage door opener, Fix changed temp control |
| 1.4.6 | Update for Tinytuya 1.11.0 and higher no need for search ID |
| 1.4.7 | Sub device added for Powermesument if mA is detectect, small bug fix and update install info to work with Docker |
| 1.4.8 | Added a new config for Thermostats and bug fix restart of the plugin see 'Updating' |
| 1.4.9 | Added a new configuration for power reading |
| 1.5.0 | Bug fix for tinytuya 1.12.3 |
| 1.5.1 | Added feeder |
| 1.5.2 | Changed the detection of a faulty login credentials or expired subscription |
| 1.5.3 | Some optimize, cleanup, turn down chattiness |
| 1.5.4 | Add new Curtain, heater control and custom scale for thermostat with deviant behavior |
| 1.5.5 | Add min/max for set devices |
| 1.5.6 | Fixed colour control and added Energy breaker switch|
| 1.5.7 | Add water leak sensor and presence sensors |
| 1.5.8 | Add Irrigation Control and smokesensor |
| 1.5.9 | Add new switch device |
| 1.6.0 | Add Starlight and Smart Wireless Switch M4 device |
| 1.6.1 | Add PJ2101A 1P WiFi Smart Meter device |
| 1.6.2 | Add Smart Siren and boiler device |
| 1.6.3 | Add Smart lock |
| 1.6.4 | Add Dehumidifier |
| 1.6.5 | Add Robot vacuum cleaner |
| 1.6.6 | Add WIFI Dual Meter |
| 1.6.7 | Add Air quality sensor multifunction alarm by fratton |
| 1.6.8 | Add Air purifier and unsupported circuit breaker (DIN rail switch) |
| 1.6.9 | Add Smartheatpump by doucha2 |
| 1.7.0 | Add Scene remote |
| 1.7.1 | Add Switch Robot and lux meter |
| 1.7.2 | Add Smart Kettle and update Thermostat to 2024.1+ |
| 1.7.3 | Add SETTI+ weather station |
| 1.7.4 | Bug fixing |
| 1.7.5 | Make compatible with Bookworm |
| 1.7.6 | Add WiFi Din Rail Switch with power metering |
| 1.7.7 | Add Airconditioner |
| 1.7.8 | Add Intelligent triple heat pump |
| 1.7.9 | Add Illumination sensor |
| 1.8.0 | Modify Intelligent triple heat pump |
| 1.8.1 | Modify Irrigation device with six areas |
| 1.8.2 | Add Micro Inverter SP Series 800 by romaint2b |
| 1.8.3 | Add LSC smart outdoor lamp with camera (Light only!) |
| 1.8.4 | Bugfix multi-switch device |
| 1.8.5 | Add Lawn Mower |
| 1.8.6 | Fix scaling issue with some values |
| 1.8.7 | Changed energy calculation by DKTigra |
| 1.8.8 | Fix for waterleak sensor |
| 1.8.9 | Fix for devices with no ip |
| 1.9.0 | Add Smart Soil Sensor |
| 1.9.1 | Add Pool temperature Sensor |
| 1.9.2 | Add WiFi Digital Meter |
| 1.9.3 | Add unsupported airconditioner |
| 1.9.4 | Add unsupported dehumidifier |
| 1.9.5 | Update for Python >3.11 |
| 1.9.6 | Add unsupported roller shutter |
| 1.9.7 | Fix category tdq to switch |
| 1.9.8 | Add unsupported roller shutter |
| 1.9.9 | Add extra control powermeter |
| 2.0.0 | Add support for AV-TTW5-W/RH Ventilator |
| 2.0.1 | Add support for Caravan and Home Air Conditioner AC3501 |
| 2.0.2 | Add support for 8ch Tuya Wireless Switch |
| 2.0.3 | Add a second channel cover control |
| 2.0.4 | Add Power meter with dual channel by romaint2b |
| 2.0.5 | Update for  Smart Scene Switch 4 Gang support #133 |
| 2.0.6 | Add Presence sensor with switch support #132 |
| 2.0.7 | Fix issue #137, #138 |
| 2.0.8 | Polling interval issue #141 |
| 2.0.9 | Dirty fix for device detection Issue #150 |
| 2.1.0 | Add Thermostat Device issue #147 |
| 2.1.1 | Fix issue #153 |
| 2.1.2 | Add outside lamp #156 |
| 2.1.3 | Add EV-Chargers #145 #148 |
| 2.1.4 | Fix for issue #147 #157 |
| 2.1.5 | Merge lightsensor in to sensor group |
| 2.1.6 | Add Contact Sensor (category mismatch) |
| 2.1.7 | Reduce api calls |
| 2.1.8 | Add W2839 Pool Digital Monitor #166 |
| 2.1.9 | Fix update to Domoticz 2025.1 |
| 2.2.0 | remove update to Domoticz 2025.1 was bug |
| 2.2.1 | Add Aromatherapy |
| 2.2.2 | Add Extra Mower devices |
| 2.2.3 | Fix Aromatherapy |
| 2.2.4 | Add another variant of the cover control |
| 2.2.5 | Add another variant Powercontrol |
| 2.2.6 | Update Smartlock #176 |
| 2.2.7 | Update CO detection/alarm device #179 |
| 2.2.8 | Update Dehumidifier MEDION DH30S #180 |
| 2.2.9 | Fix bug with vacuum #178 |
| 2.3.0 | Add new window smart remote control system |
| 2.3.1 | Fixed humidity can not have decimals #183 |
| 2.3.2 | Fixed cover channel 2 #184 |
| 2.3.3 | Add multi-channel weather station #187 |
| 2.3.4 | Add mismatch pir deivce #188 |
| 2.3.5 | Modification for Thermostat #190 |
| 2.3.6 | Add Cover detection #192 |
| 2.3.7 | Modification for Sensor detected as Switch #193 |
| 2.3.8 | Add EPT ultrasonic sensor 3m #194 |
| 2.3.9 | Add Siren function to Camera #195 |
| 2.4.0 | Add Add CKM-01 device #196 |
| 2.4.1 | Fix color (de)coding #199 |
| 2.4.2 | Fix issue with 'tdq' catagory devices #201 |
| 2.4.2a | Update some small code #206 |
| 2.4.3 | Added smartlock |
| 2.4.4 | Add all pull request from Kofec |
| 2.4.5 | Add refresh button functionality and bug fixes |
| 3.0.0-rc.1 | Merge Master branch changes (2.4.0-2.4.5) into Hybrid |
| 3.0.0-rc.2 | Add refresh button functionality (Mode5) from PR #211 |
| 3.0.0-rc.3 | Weather station barometer/rain units (PR #210) and multi-zone irrigation support (PR #209) |
| 3.0.0 | Release of hybrid version |
| 3.0.1 | Fix for category detection of 'tdq' |
| 3.0.2 | Fix infrared device support and command handling bugs |
| 3.0.3 | fix: prevent IR/sub-devices from crashing the whole poll run |
| 3.0.4 | DPS mapping robustness: skip schema entries without dp_id, add DeviceModelMapping fallback for DPs missing from getdps() |
| 3.0.5 | Add missing DeviceModelMapping() helper (fix NameError during cloud-init for all devices) |
| 3.0.6 | Cloud fallback for non-local devices in local poll path (fixes covers timing out after 3 minutes) |
| 3.0.7 | Fix local status fetch for Tuya v3.4 devices |
| 3.0.8 | Fix battery device detection, remove dead code (Arjan), drop bare excepts (PR #214 alternative) |
| 3.0.9 | Add SmartLock unlock methods #205 |
| 3.1.0 | Add aromatherapy device #200 |
| 3.1.1 | Add RGBW/RGBWW white channel support to draw_tool commands for RGBIC lights #200 |
| 3.1.2 | fix(local): fire-and-forget for Tuya 3.1 devices to avoid Err 901 cloud fallback (#216) |
| 3.1.3 | fix(powermeter): label 3-phase units by phase letter only when multiple phases are present (#217) |
| 3.1.4 | Added pull request qxj weather station: Wind device from the wind direction |
| 3.1.5 | Local connection: leave covered devices out of the cloud poll |
| 3.1.6 | Skip all v3.1 devices in start_local_listeners (fix Télé plug and future v3.1 devices) (#216) |
| 3.1.7 | Add RGB LED ring as Unit 2 for socket devices with switch_led + work_mode + colour_data |
| 3.1.8 | Fix light colour control: set work_mode to colour before colour_data, fix Colour typo, respect work_mode for humidifier RGB state #200 |
| 3.1.9 | Add Thermor Niseko HVAC support (turbo/quiet/sleep/energy_save/healthy units, half-degree temp scale) thanks @Chrominator |
| 3.2.0 | Cloud usage tracking (API calls and Pulsar messages per day, with monthly forecast and warnings), two 'credits' Custom Sensor devices, extended INFO logging of LAN and Pulsar messages including translated TinyTuya error codes, realtime devices overview at startup thanks @Arjan|
| 3.2.1 | Structured logging |
| 3.2.2 | Fix the TypeError: 'NoneType' object is not callable error |
| 3.2.3 | Bump version to 3.2.3 and sync documentation (AGENTS.md, plugin.py header) |
| 3.2.4 | Fix orphaned device sub-units: run the orphaned scan once per startup instead of per device per heartbeat |
| 3.2.5 | Fix Pulsar fast-path updates being overwritten by stale cloud-poll values; add `source=` tag to `UpdateDomoticz()` log lines. |
| 3.2.6 | Fix Tuya colour round-trip (#226): decode v1 7-byte hex, keep v2 6-byte, stop scaling RGB by v, add slider helper, invert temp on read, pack hex on write, guard `set_colour()`. |
| 3.2.6a | Fix colour wheel / scaling issue for v2 devices #229 (sieger82) |
| 3.2.7 | Add Tuya security camera support (cdsxj), 21 units including real motion sensor on Unit 21 #227 |
| 3.2.8 | Quiet transient LAN errors (901/904/905) from push/heartbeat sources #200 |
| 3.2.9 | Fix Refresh button (TypeError and false orphaned devices) #230 (kofec) |
| 3.3.0 | Fix Pulsar fast path for switch/sensor devices (T & H Sensor) to update Humidity and Temp+Hum units #231 |
| 3.3.1 | Add Wall Mounted Heater extras: louver, open-window and level controls (Units 19-23) #232 |
| 3.3.2 | Hybrid control, Pulsar realtime, credits |
| 3.3.3 | Fix multi-gang switch commands |
| 3.3.4 | Add Led Strip #237 |
| 3.3.5 | Add Redkey R10 device (vacuum cleaner) #236 |
| 3.3.6 | Fix stale values with cloud #235 |
| 3.3.7 | Support dehumidifiers that report `range` instead of `step` (Vibrix DryFlow20 Pro) |
| 3.3.8 | Fix Smart Led Strip colour/brightness (#237): decode the v2 6-byte colour frame on `colour_data`, choose the write layout from the device's reported value, and use `colour_data`'s `v` for brightness when there is no `bright_value` DP |
| 3.3.9 | Smart Led Strip (#237): send colour, mode and switch as one `control_data` DP instruction (the DP Tuya's app uses for stepless colour/brightness), decode `colour_data` in white mode on devices without a white DP, and widen the bundled cloud fallback to the packed hex value |
| 3.4.0 | Repair leftover `(NOT SUPPORTED)`/`(Unknown Device)` Text placeholders on Unit 1 of switch devices in place (keeps unit number/IDX), update `switch_9` in the multi-gang status loop, and add the device's own `add_ele` kWh counter as an inactive Unit 23 next to the integrated Unit 14 |
| 3.4.0A | Smart Led Strip (#237) colour round-trip: reuse the device's own `colour_data` H/S when only brightness changes so the payload reproduces the reported frame byte-for-byte (`00e003d203e8`), always pack the v2 layout for `control_data` devices (also at low brightness), log `colour_data` and `control_data` together, and decode/log the colour read from `colour_data` |
| 3.4.0B | Report a device that was deleted in Domoticz (all units gone) while Tuya still reports it with one clear `event="device removed"` line instead of `Device read failed` on every heartbeat, and skip it before the LAN/cloud read so it stops costing API calls |