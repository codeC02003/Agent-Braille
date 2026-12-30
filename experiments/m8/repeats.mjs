// 5 repeats x 6 tasks x (ab, shot), interleaved; same frozen runner.
import {spawnSync} from 'node:child_process';
const T=['unit_temp','unit_length','timer_pause','timer_set','life_block','life_row'],J=[];for(let i=0;i<5;i++)for(const t of T)J.push(t+':ab',t+':shot');
spawnSync('node',['m8/agent.mjs','m8/repeats.json','haiku',...J],{stdio:['ignore','inherit','ignore']});
