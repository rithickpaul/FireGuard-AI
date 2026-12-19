const $ = id => document.getElementById(id);
const sliders = ["temp","hum","wind","dry","veg"];
const labels = {temp:v=>v+"°C",hum:v=>v+"%",wind:v=>v+" km/h",dry:v=>v+"%",veg:v=>v+"%"};
sliders.forEach(id => $(id).addEventListener("input", () => $(id+"V").textContent = labels[id]($(id).value)));
function conditions(){return {
 temperature_c:+$("temp").value, humidity_pct:+$("hum").value,
 wind_kmh:+$("wind").value, dryness:+$("dry").value/100,
 vegetation:+$("veg").value/100
};}
async function post(url,data){
 const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(data)});
 if(!r.ok) throw new Error("API error "+r.status);
 return r.json();
}
$("riskBtn").onclick=async()=>{
 $("riskBtn").textContent="ANALYSING...";
 try{
  const d=await post("/api/risk",conditions());
  $("score").textContent=d.risk_score;
  $("level").textContent=d.risk_level+" risk";
  $("drivers").textContent="Main drivers: "+d.main_drivers.join(", ");
  $("riskbar").style.width=d.risk_score+"%";
  $("riskbar").style.background=d.color==="red"?"#ff543f":d.color==="orange"?"#ff923f":d.color==="yellow"?"#ffc45c":"#65d6a3";
  document.querySelector(".gauge").style.background=`conic-gradient(${ $("riskbar").style.background} ${d.risk_score*3.6}deg,#293846 0deg)`;
 }catch(e){alert("Could not reach backend. Is the server running?");}
 $("riskBtn").innerHTML='ANALYSE FIRE RISK <span>→</span>';
};
$("simBtn").onclick=async()=>{
 $("simBtn").textContent="SIMULATING...";
 try{
  const d=await post("/api/simulate",{conditions:conditions(),ignition_x:15,ignition_y:10,steps:12});
  renderGrid(d.grid,d.resources);
 }catch(e){alert("Could not reach backend. Is the server running?");}
 $("simBtn").textContent="RUN SIMULATION ↗";
};
function renderGrid(grid,resources){
 const map=$("map");map.innerHTML="";
 const unitSet=new Set(resources.map(r=>r.x+","+r.y));
 grid.forEach((row,y)=>row.forEach((v,x)=>{
  const cell=document.createElement("div");cell.className="cell";
  if(v===1)cell.classList.add("burning");if(v===2)cell.classList.add("burned");
  if(unitSet.has(x+","+y))cell.classList.add("unit");
  map.appendChild(cell);
 }));
 $("resources").innerHTML=resources.map(r=>`<div class="resource"><strong>${r.unit}</strong><small>Grid (${r.x}, ${r.y}) · ${r.purpose}</small></div>`).join("");
}
