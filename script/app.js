async function loadLoker(){
  const listEl = document.getElementById('loker-list');
  const newsEl = document.getElementById('news-list');
  if(!listEl) return;
  listEl.innerHTML = 'Loading...';
  try{
    const res = await fetch('loker.json?v=' + Date.now());
    const data = await res.json();
    const today = new Date(); today.setHours(0,0,0,0);
    const aktif = data.filter(item => {
      if(item.status !== 'buka') return false;
      if(item.expire){
        const exp = new Date(item.expire);
        if(today > exp) return false;
      }
      return true;
    });
    if(aktif.length === 0){
      listEl.innerHTML = '<div class="card">Belum ada loker aktif. Cek lagi besok!</div>';
    } else {
      listEl.innerHTML = aktif.map(item => `
        <div class="card">
          <h3>${item.judul}</h3>
          <p><b>${item.perusahaan}</b> • ${item.lokasi}<br>
          💰 ${item.gaji} • 🎓 ${item.pendidikan}<br>
          ${item.deskripsi}<br>
          ⏰ Tutup: ${item.expire}</p>
          <a class="btn" href="https://wa.me/${item.wa}" target="_blank">💬 LAMAR VIA WA</a>
        </div>`).join('');
    }
    // Load News
    if(newsEl){
      const resNews = await fetch('loker_news.json?v=' + Date.now());
      const news = await resNews.json();
      const newsAktif = news.filter(n => !n.expire || new Date(n.expire) >= today);
      newsEl.innerHTML = newsAktif.map(n => `<div class="card news"><b>📰 ${n.judul}</b><p>${n.isi}</p></div>`).join('');
    }
  }catch(e){
    listEl.innerHTML = '<div class="card">Gagal load loker.json. Cek nama file & format JSON!</div>';
  }
}
document.addEventListener('DOMContentLoaded', loadLoker);
