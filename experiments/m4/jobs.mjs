// 117 runs: ab+ax on all 45, screenshots once (same look), no-FOCUS ablation on form/login html, unadapted AB on canvas as negative control
const T=['login','search','form','cart','settings'],V=[0,1,2],J=[];
for(const v of V)for(const t of T){for(const u of ['html','custom','canvas'])J.push([t,v,'ab',u],[t,v,'ax',u]);J.push([t,v,'shot','html']);if('login form search'.includes(t))J.push([t,v,'abnf','html'])}
J.push(['login',0,'abv','canvas'],['cart',0,'abv','canvas'],['settings',0,'abv','canvas']);export default J;
