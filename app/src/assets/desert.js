
(() => {
  "use strict";
  const $=s=>document.querySelector(s), $$=s=>[...document.querySelectorAll(s)];
  const root=document.documentElement;
  function apply(night){
    root.classList.toggle("night",night);
    $$("[data-theme]").forEach(button=>{
      button.setAttribute("aria-label",night?"Switch to daylight":"Switch to night");
      button.querySelector("path").setAttribute("d",night?
        "M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5":
        "M20 15A9 9 0 0 1 9 4a9 9 0 1 0 11 11Z");
    });
    $('meta[name="theme-color"]').content=night?"#101e35":"#fff9ee";
  }
  apply(root.classList.contains("night"));
  $$("[data-theme]").forEach(b=>b.onclick=()=>{
    const night=!root.classList.contains("night");apply(night);
    try{localStorage.setItem("ona.theme",night?"night":"day")}catch{}
  });
  const hero=$("#hero");
  // Align each flight with the same clock across native Home and Events navigations.
  if(hero) {
    const syncFlight=()=>hero.querySelectorAll(".fly,.wing").forEach(el=>{
      for(const a of el.getAnimations()){
        const duration=a.effect.getTiming().duration;
        if(duration>0)a.currentTime=Date.now()%duration;
      }
    });
    syncFlight();
    window.addEventListener("pageshow",syncFlight);
  }
  if(hero&&!matchMedia("(prefers-reduced-motion:reduce)").matches)
    window.addEventListener("scroll",()=>hero.style.setProperty("--scroll",Math.min(400,Math.max(0,scrollY))),{passive:true});
  if($("#filters")){
    const choices=$$("[data-pick]"),area=$("#area"),rows=$$(".feat .fc");
    const more=$("#show-more");
    let topic="",expanded=false;
    more.onclick=()=>{
      expanded=!expanded;
      refresh();
      if(!expanded)more.scrollIntoView({block:"center"});
    };
    function refresh(){
      let count=0;
      rows.forEach(row=>{
        const match=(!topic||row.dataset.topic===topic)&&(!area.value||area.value===row.dataset.place);
        if(match)count++;
        row.hidden=!match||(!expanded&&count>5);
      });
      choices.forEach(b=>b.setAttribute("aria-pressed",b.dataset.pick===topic));
      $("#no-picks").hidden=!!count;
      more.hidden=count<=5;
      more.setAttribute("aria-expanded",expanded);
      more.querySelector("span").textContent=expanded?"Show less":"Show more";
    }
    choices.forEach(b=>b.onclick=()=>{topic=b.dataset.pick===topic?"":b.dataset.pick;expanded=false;refresh()});
    area.onchange=()=>{expanded=false;refresh()};refresh();
  }
  const backend=document.body.dataset.backend, api=window.members;
  const bucket="ona-event-photos",files="/storage/v1/object/", table="/rest/v1/ona_event_photos";
  const photos=new Map(), editor=$("[data-photo-editor]");
  function setPhoto(img){
    const name=photos.get(img.dataset.photoId);
    if(!img.dataset.default)img.dataset.default=img.getAttribute("src");
    img.onerror=()=>{img.onerror=null;img.src=img.dataset.default};
    const src=name?backend+files+"public/"+bucket+"/"+name:img.dataset.default;
    if(img.getAttribute("src")!==src)img.src=src;
  }
  function paint(){ $$("[data-photo-id]").forEach(setPhoto); }
  function insert(host,id,cat){
    host.querySelector(".event-photo")?.remove();
    const img=document.createElement("img");img.alt="";img.className="event-photo";
    img.dataset.photoId=id;
    const fallback=({music:0,market:1,"food-drink":1,"theater-arts":2,outdoors:3,sports:5})[cat]??4;
    img.src="/assets/desert/"+fallback+".webp";host.prepend(img);setPhoto(img);
  }
  window.desertPhotos={
    sheet(e){insert($("#s-hero"),e.id,e.cat)},
    saved(){
      const entries=api.entries;
      $$("#savedlist [data-k]").forEach(card=>{
        const item=entries[card.dataset.k];
        if(item?.type==="event")insert(card.querySelector(".thumb"),item.k.slice(6),item.cat);
      });
    }
  };
  async function index(){
    if(!navigator.onLine || !backend || !($("[data-photo-id]")||$("#savedlist")))return;
    for(let start=0;;start+=500){
      let path=table+"?select=event_id,filename&order=event_id&limit=500&offset="+start;
      if(editor)path+="&event_id=eq."+encodeURIComponent(editor.dataset.photoEditor);
      const rows=await api.request(path);
      for(const row of rows)if(/^[a-f0-9-]{36}\.jpg$/.test(row.filename))photos.set(row.event_id,row.filename);
      if(rows.length<500)break;
    }
    paint();
  }
  const loaded=index().then(()=>true).catch(()=>false);
  async function resize(file){
    if(!file || !/^image\/(jpeg|png|webp)$/i.test(file.type) || file.size>15*1024*1024)
      throw Error("Select a JPEG, PNG or WebP up to 15 MB.");
    const bitmap=await createImageBitmap(file);
    const scale=Math.min(1,1600/Math.max(bitmap.width,bitmap.height));
    const canvas=document.createElement("canvas");
    canvas.width=Math.max(1,Math.round(bitmap.width*scale));
    canvas.height=Math.max(1,Math.round(bitmap.height*scale));
    const ctx=canvas.getContext("2d");ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);
    ctx.drawImage(bitmap,0,0,canvas.width,canvas.height); bitmap.close();
    const blob=await new Promise(resolve=>canvas.toBlob(resolve,"image/jpeg",.84));
    if(!blob||blob.size>2097152)throw Error("Please choose a smaller image.");
    return blob;
  }
  async function setupEditor(){
    if(!editor)return;
    const user=api.user;
    editor.hidden=true;
    if(!user)return;
    const permitted=await api.request("/rest/v1/rpc/ona_photo_editor",{method:"POST",data:{}});
    if(permitted!==true||!(await loaded)||user!==api.user)return;
    const id=editor.dataset.photoEditor;
    editor.innerHTML=`<input type="file" accept="image/jpeg,image/png,image/webp" hidden>
      <button class="btn outline" data-choose></button>
      <button class="ink" data-default>Use default</button>
      <p role="status"></p>`;
    editor.hidden=false;
    const file=editor.querySelector("input"),choose=editor.querySelector("[data-choose]"),
      revert=editor.querySelector("[data-default]"),status=editor.querySelector("p");
    function buttons(){
      choose.textContent=photos.has(id)?"Replace photo":"Add event photo";
      revert.hidden=!photos.has(id);choose.disabled=revert.disabled=false;
    }
    const discard=name=>api.request(files+bucket,{method:"DELETE",data:{prefixes:[name]}}).catch(()=>{});
    async function update(input){
      if(user!==api.user||choose.disabled)return;
      const old=photos.get(id);
      choose.disabled=revert.disabled=true;status.textContent="Saving…";
      try{
        if(input){
          const photo=await resize(input),name=crypto.randomUUID()+".jpg";
          await api.request(files+bucket+"/"+name,{method:"POST",data:photo});
          try{await api.request(table+"?on_conflict=event_id",{method:"POST",data:{event_id:id,filename:name},
            headers:{Prefer:"resolution=merge-duplicates,return=minimal"}});
          }catch(err){if(err.status>=400 && err.status<500)await discard(name);throw err}
          photos.set(id,name);
        }else{
          await api.request(table+"?event_id=eq."+encodeURIComponent(id),{method:"DELETE"});
          photos.delete(id);
        }
        paint();status.textContent=input?"Photo published.":"Default restored.";
        if(old)await discard(old);
      }catch(e){
        status.textContent=/^(Select|Please choose)/.test(e.message)?e.message:"Could not save the photo. Try again.";
      }finally{file.value="";buttons()}
    }
    buttons();choose.onclick=()=>file.click();
    file.onchange=()=>{if(file.files[0]&&confirm("Publish this photo on the event listing?"))update(file.files[0]);else file.value=""};
    revert.onclick=()=>{if(confirm("Remove the uploaded photo and restore the default?"))update(null)};
  }
  document.addEventListener("ona-account",()=>setupEditor().catch(()=>{}));
})();
