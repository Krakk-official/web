const corsHeaders = {
  "Access-Control-Allow-Origin": "https://krakk-official.github.io",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type",
  "Content-Type": "application/json; charset=utf-8"
};
const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers:corsHeaders});
const clean=(v,max=180)=>String(v||"").trim().replace(/[<>]/g,"").slice(0,max);
async function ipHash(ip){const bytes=new TextEncoder().encode(ip||"unknown");const digest=await crypto.subtle.digest("SHA-256",bytes);return [...new Uint8Array(digest)].map(x=>x.toString(16).padStart(2,"0")).join("");}
export default {
 async fetch(request,env){
  if(request.method==="OPTIONS")return new Response(null,{headers:corsHeaders});
  const url=new URL(request.url);
  if(url.pathname==="/health")return json({ok:true,service:"AL345 Squad Finder"});
  if(url.pathname!=="/posts")return json({error:"Not found"},404);
  if(request.method==="GET"){
   const {results}=await env.DB.prepare("SELECT squad_id,game,nickname,player_id,rank,role,mode,play_at,note,created_at,expires_at FROM mabar_posts WHERE expires_at > ? ORDER BY created_at DESC LIMIT 100").bind(new Date().toISOString()).all();
   return json({posts:results||[]});
  }
  if(request.method!=="POST")return json({error:"Method not allowed"},405);
  let body;try{body=await request.json();}catch{return json({error:"Data tidak valid."},400);}
  const allowed=["Mobile Legends","Free Fire","PUBG Mobile","Roblox","Genshin Impact","Honkai: Star Rail"];
  const game=clean(body.game,40),nickname=clean(body.nickname,28),playAt=new Date(body.play_at);
  if(!allowed.includes(game)||!nickname||Number.isNaN(playAt.getTime())||playAt.getTime()<Date.now()-60000)return json({error:"Game, nickname, atau jadwal tidak valid."},400);
  if(playAt.getTime()>Date.now()+30*86400000)return json({error:"Jadwal maksimal 30 hari ke depan."},400);
  const ip=await ipHash(request.headers.get("CF-Connecting-IP"));
  const recent=await env.DB.prepare("SELECT COUNT(*) AS total FROM mabar_posts WHERE ip_hash=? AND created_at > ?").bind(ip,new Date(Date.now()-10*60000).toISOString()).first();
  if((recent?.total||0)>=3)return json({error:"Terlalu banyak posting. Coba lagi 10 menit."},429);
  const created=new Date().toISOString(),expires=new Date(Date.now()+86400000).toISOString();
  const squadId="A3-"+crypto.randomUUID().replace(/-/g,"").slice(0,8).toUpperCase();
  const post={squad_id:squadId,game,nickname,player_id:clean(body.player_id,40),rank:clean(body.rank,32),role:clean(body.role,32),mode:clean(body.mode,40),play_at:playAt.toISOString(),note:clean(body.note,180),created_at:created,expires_at:expires};
  await env.DB.prepare("INSERT INTO mabar_posts (squad_id,game,nickname,player_id,rank,role,mode,play_at,note,created_at,expires_at,ip_hash) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)").bind(post.squad_id,post.game,post.nickname,post.player_id,post.rank,post.role,post.mode,post.play_at,post.note,created,expires,ip).run();
  return json({ok:true,post},201);
 }
}
