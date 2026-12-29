
/* Supabase Auth and owner-scoped saves. Only a public API key belongs on this site. */
(() => {
  "use strict";
  const {backend, key} = document.body.dataset;
  const sessionKey = "ona.account.v1";
  let account = null, token = "", revision = 0, next = null, timer, busy = false;
  let entries = Object.create(null);
  function session(){
    try { return JSON.parse(localStorage.getItem(sessionKey)||"null"); } catch { return null; }
  }
  async function request(path, {method="GET", data, auth="", headers={}}={}){
    if (!backend || !key) throw Error("The account service is unavailable.");
    const opts={method,cache:"no-store",credentials:"omit",headers:{apikey:key,...headers}};
    if(auth) opts.headers.Authorization="Bearer "+auth;
    if(data instanceof Blob) {
      opts.body=data; opts.headers["Content-Type"]=data.type;
    } else if(data!==undefined){
      opts.body=JSON.stringify(data);opts.headers["Content-Type"]="application/json";
    }
    const controller=new AbortController();
    const deadline=setTimeout(()=>controller.abort(),data instanceof Blob?45000:15000);
    let response;
    try{response=await fetch(backend+path,{...opts,signal:controller.signal});}
    finally{clearTimeout(deadline);}
    if(!response.ok){
      const err=Error("Request failed");err.status=response.status;
      if(response.status===401 && auth && auth===token){localStorage.removeItem(sessionKey);reset();}
      throw err;
    }
    const body=await response.text();
    return body?JSON.parse(body):null;
  }
  function draw(){
    document.documentElement.classList.remove("restoring");
    document.querySelectorAll("[data-member]").forEach(node=>node.hidden=!account);
    document.querySelectorAll("[data-gate]").forEach(node=>node.hidden=!!account);
    document.querySelectorAll("[data-account]").forEach(node=>node.setAttribute("aria-label",account?"My account":"Sign in"));
    window.ONA?.paint();
    document.dispatchEvent(new Event("ona-account"));
  }
  function reset(){
    clearTimeout(timer);
    ++revision;account=null;token="";entries=Object.create(null);
    draw();
  }
  const dlg=document.createElement("dialog");
  dlg.className="authbox";
  dlg.setAttribute("aria-labelledby","auth-title");
  document.body.append(dlg);
  dlg.addEventListener("close",()=>{next=null;dlg.replaceChildren()});
  function form(mode="signin",message=""){
    const signup=mode==="signup",member=!!account;
    dlg.innerHTML=`<button type="button" class="dismiss" aria-label="Close">×</button>
      <img src="/assets/logo-circle.png" alt="" width="49" height="49">
      <h2 id="auth-title">${member?"My account":signup?"Create an account":"Sign in to save content"}</h2>
      ${member?'<p class="email"></p><button class="btn primary block" data-logout>Sign out</button>':`
      <form><label>Email<input type="email" required autocomplete="email" name="email"></label>
      <label>Password<input type="password" required name="password" autocomplete="${signup?"new-password":"current-password"}" ${signup?'minlength="8" placeholder="At least 8 characters"':""}></label>
      <button type="submit" class="btn primary block">${signup?"Create account":"Sign in"}</button>
      <button class="change ink" type="button">${signup?"Already a member? Sign in":"Create an account"}</button></form>`}
      <p role="status"></p>`;
    const status=dlg.querySelector('[role="status"]');
    status.textContent=message;
    dlg.querySelector(".dismiss").onclick=()=>dlg.close();
    if(member){
      dlg.querySelector(".email").textContent=account.email;
      dlg.querySelector("[data-logout]").onclick=()=>{
        const prior=token;
        localStorage.removeItem(sessionKey);
        reset();dlg.close();
        request("/auth/v1/logout?scope=local",{method:"POST",auth:prior}).catch(()=>{});
      };
    }else{
      dlg.querySelector(".change").onclick=()=>form(signup?"signin":"signup");
      const f=dlg.querySelector("form");
      f.onsubmit=async e=>{
        e.preventDefault();
        const btn=f.querySelector('[type="submit"]');
        if(btn.disabled)return;
        btn.disabled=true;status.textContent=signup?"Creating account…":"Signing in…";
        const data={email:f.elements.email.value.trim(),password:f.elements.password.value};
        try{
          const route=signup?"/signup?redirect_to="+encodeURIComponent(location.origin+"/"):"/token?grant_type=password";
          const s=await request("/auth/v1"+route,{method:"POST",data});
          if(!f.isConnected)return;
          if(!s?.access_token){
            form("signin","Check your email to confirm your account, then sign in here.");return;
          }
          await connect(s);
          if(account && dlg.open){
            const action=next;next=null;dlg.close();
            if(action) action();
          }
        }catch(err){
          status.textContent=err.status===429?"Please wait a few minutes before trying again.":
            err.status===400||err.status===422?(signup?"Check your email address and password.":"Check your email, password and account confirmation."):
            "Could not connect to your account. Please try again.";
        }finally{btn.disabled=false;}
      };
    }
    if(!dlg.open)dlg.showModal();
  }
  function validate(item){
    return item && typeof item.k==="string" && /^(event|hike|trail|biz):/.test(item.k) &&
      typeof item.title==="string" && /^\/[ehbt]\/[a-z0-9_-]+\/$/i.test(item.url) &&
      ["want","weekend","done"].includes(item.list);
  }
  async function connect(s){
    const version=++revision;
    if(!s) { reset();return; }
    if(!s.expires_at && s.expires_in)s.expires_at=Math.floor(Date.now()/1000)+s.expires_in;
    if(!s.expires_at || Date.now()/1000>s.expires_at-60){
      s=await request("/auth/v1/token?grant_type=refresh_token",{method:"POST",data:{refresh_token:s.refresh_token}});
    }
    const auth=s.access_token;
    const user=await request("/auth/v1/user",{auth});
    if(!user?.id||!user.email||user.is_anonymous||!user.email_confirmed_at) throw Error("Sign in required");
    if(version!==revision)return;
    const expiry=s.expires_at||Math.floor(Date.now()/1000)+s.expires_in;
    const record=JSON.stringify({access_token:auth,refresh_token:s.refresh_token,expires_at:expiry});

    const fresh=Object.create(null);
    for(let start=0;;start+=500){
      const rows=await request("/rest/v1/ona_saves?select=item&owner_id=eq."+encodeURIComponent(user.id)+"&order=item_key&limit=500&offset="+start,{auth});
      for(const {item} of rows)if(validate(item))fresh[item.k]=item;
      if(rows.length<500)break;
    }
    if(version!==revision)return;
    if(localStorage.getItem(sessionKey)!==record)localStorage.setItem(sessionKey,record);
    token=auth;account=user;entries=fresh;
    clearTimeout(timer);
    timer=setTimeout(restore,Math.max(1000,expiry*1000-Date.now()-55000));
    draw();
  }
  async function restore(){
    const attempt=revision+1;
    try{ await connect(session()); }
    catch(err){if(revision!==attempt)return; reset(); if(err.status===400||err.status===401)localStorage.removeItem(sessionKey);}
  }
  async function write(k,item){
    if(!account||!token)throw Error("Sign in required");
    if(busy)throw Error("Wait for the previous save.");
    busy=true;
    const user=account.id;
    try{
      const root="/rest/v1/ona_saves";
      if(item){
        if(!validate(item)||item.k!==k)throw Error("Invalid item");
        await request(root+"?on_conflict=owner_id,item_key",{auth:token,method:"POST",
          data:{owner_id:user,item_key:k,item},headers:{Prefer:"resolution=merge-duplicates,return=minimal"}});
      }else{
        await request(root+"?owner_id=eq."+encodeURIComponent(user)+"&item_key=eq."+encodeURIComponent(k),{auth:token,method:"DELETE"});
      }
      if(account?.id!==user)throw Error("Account changed");
      if(item)entries[k]=item;else delete entries[k];
      window.ONA.paint();
    }finally{busy=false;}
  }
  window.members={
    get user(){return account?.id||null},
    get entries(){return {...entries}},
    request:(url,options)=>request(url,{...options,auth:token}),
    write,
    require(fn){if(account)return true;next=fn;form();return false}
  };
  document.addEventListener("click",evt=>{
    if(evt.target.closest("[data-account]"))form();
  });
  window.addEventListener("storage",evt=>{if(!evt.key||evt.key===sessionKey){reset();if(dlg.open)dlg.close();restore();}});
  window.addEventListener("pageshow",evt=>{if(evt.persisted){reset();restore();}});
  window.addEventListener("pagehide",()=>{reset();if(dlg.open)dlg.close()});
  if(/(?:^#|&)access_token=/.test(location.hash))history.replaceState(null,"",location.pathname+location.search);
  document.addEventListener("DOMContentLoaded",restore);
})();
