// M9 tasks again (seen apps). 3 repeats x 6 tasks x (ab, shot), interleaved.
import {spawnSync} from 'node:child_process';
const T=['proj_one','proj_task','text_upper','text_lower','chess_e4','chess_nf3'],J=[];for(let i=0;i<3;i++)for(const t of T)J.push(t+':ab',t+':shot');
spawnSync('node',['m10/agent.mjs','m10/results.json','haiku',...J],{stdio:['ignore','inherit','ignore']});
