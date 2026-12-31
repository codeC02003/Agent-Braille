// 3 repeats x 6 tasks in one mode. usage: node m11/final.mjs ab|shot
import {spawnSync} from 'node:child_process';
const m=process.argv[2],T=['graph_sq','graph_sin','salary_alex','salary_sam','game_ttt','game_mine'],J=[];for(let i=0;i<3;i++)for(const t of T)J.push(t+':'+m);
spawnSync('node',['m11/agent.mjs',`m11/results-${m}.json`,'haiku',...J],{stdio:['ignore','inherit','ignore']});
