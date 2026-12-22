const CACHE_NAME="al345-shell-v15";
const SHELL=[
  "./",
  "./index.html",
  "./gaming.html",
  "./theme.css",
  "./visitor.js",
  "./panduan.html",
  "./cara-mengatasi-lag-game-android.html",
  "./cara-menghitung-win-rate-mobile-legends.html",
  "./generator-nickname-game.html",
  "./cara-mengatasi-ping-tinggi-game-android.html",
  "./cara-setting-sensitivitas-free-fire.html",
  "./cara-mengurangi-recoil-pubg-mobile.html",
  "./cara-mengatasi-roblox-tidak-bisa-login.html",
  "./manifest.webmanifest",
  "./icon.svg",
  "./about.html",
  "./privacy.html",
  "./disclaimer.html",
  "./data/redeem-codes.json",
  "./data/game-updates.json",
  "./data/game-spotlight.json",
  "./data/roblox-trending.json",
  "./data/roblox-watchlist.json"
];
self.addEventListener("install",event=>{
  event.waitUntil(caches.open(CACHE_NAME).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting()));
});
self.addEventListener("activate",event=>{
  event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(key=>key.startsWith("al345-shell-")&&key!==CACHE_NAME).map(key=>caches.delete(key)))).then(()=>self.clients.claim()));
});
self.addEventListener("fetch",event=>{
  const request=event.request;
  if(request.method!=="GET")return;
  const url=new URL(request.url);
  if(url.origin!==self.location.origin)return;
  if(request.mode==="navigate"){
    event.respondWith((async()=>{
      try{
        const response=await fetch(request);
        if(response.ok){const cache=await caches.open(CACHE_NAME);await cache.put(request,response.clone());}
        return response;
      }catch(error){
        return (await caches.match(request,{ignoreSearch:true}))||(await caches.match(new URL("./",self.registration.scope)))||Response.error();
      }
    })());
    return;
  }
  if(url.pathname.endsWith(".json")){
    event.respondWith((async()=>{
      const cache=await caches.open(CACHE_NAME);
      const key=new Request(url.origin+url.pathname);
      try{
        const response=await fetch(request);
        if(response.ok)await cache.put(key,response.clone());
        return response;
      }catch(error){
        return (await cache.match(key))||Response.error();
      }
    })());
    return;
  }
  event.respondWith((async()=>{
    const cached=await caches.match(request);
    if(cached)return cached;
    try{
      const response=await fetch(request);
      if(response.ok){const cache=await caches.open(CACHE_NAME);await cache.put(request,response.clone());}
      return response;
    }catch(error){return Response.error();}
  })());
});
