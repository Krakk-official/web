/* AL345 shared page-view counter. One record per page load, not per in-page tab switch. */
(()=>{
 const API="https://qvbilbkbhoruztqisdoa.supabase.co/rest/v1/rpc/al345_record_visit";
 const KEY="sb_publishable_I50ujGl2bXar8X5p7uxYkg_N4Wj29Vx";
 const TOKEN_KEY="al345_visitor_token_v1";
 const today=document.getElementById("visitorToday");
 const total=document.getElementById("visitorTotal");
 async function record(){
  try{
   let token="";
   try{token=localStorage.getItem(TOKEN_KEY)||"";}catch(storageReadError){}
   if(!token){
    token=crypto.randomUUID?crypto.randomUUID():"a3-"+Date.now().toString(36)+"-"+Math.random().toString(36).slice(2);
    try{localStorage.setItem(TOKEN_KEY,token);}catch(storageWriteError){}
   }
   const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(token));
   const hash=Array.from(new Uint8Array(digest),b=>b.toString(16).padStart(2,"0")).join("");
   const response=await fetch(API,{method:"POST",headers:{apikey:KEY,"Content-Type":"application/json"},body:JSON.stringify({p_visitor_hash:hash}),cache:"no-store"});
   if(!response.ok)throw new Error("HTTP "+response.status);
   const payload=await response.json(),stats=Array.isArray(payload)?payload[0]:payload;
   if(!stats)throw new Error("Statistik belum tersedia");
   if(today)today.textContent=Number(stats.today_visitors||0).toLocaleString("id-ID");
   if(total)total.textContent="Total kunjungan: "+Number(stats.total_visitors||0).toLocaleString("id-ID");
  }catch(error){
   if(today)today.textContent="—";
   if(total)total.textContent="Statistik belum tersedia";
   console.warn("AL345 visitor counter:",error);
  }
 }
 record();
})();
