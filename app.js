/* ---------- outils ---------- */
const $=s=>document.querySelector(s);
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const fmt=n=>n==null?"–":n>=1e6?(n/1e6).toFixed(1).replace(".",",").replace(",0","")+" M":n>=1e4?Math.round(n/1e3)+" k":n>=1e3?(n/1e3).toFixed(1).replace(".",",")+" k":String(n);
const fr=n=>n==null?"–":n.toLocaleString("fr-FR");
const fx=r=>r==null?"–":"×"+(r>=100?Math.round(r):r.toLocaleString("fr-FR",{maximumFractionDigits:1}));
const med=a=>{if(!a.length)return null;const s=[...a].sort((x,y)=>x-y),m=s.length>>1;return s.length%2?s[m]:(s[m-1]+s[m])/2};
const norm=s=>String(s||"").toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g,"");
const ICON={
 home:'<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
 play:'<rect x="3" y="3" width="18" height="18" rx="3"/><path d="m10 8.5 5.5 3.5-5.5 3.5z"/>',
 quote:'<path d="M4 7h6v6H6c0 2 1 3 3 4M14 7h6v6h-4c0 2 1 3 3 4"/>',
 more3:'<circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/>', dots:'<circle cx="6" cy="17" r="1.6"/><circle cx="10" cy="11" r="1.6"/><circle cx="15" cy="13" r="1.6"/><circle cx="18" cy="6" r="1.6"/><path d="M3 3v18h18"/>',
 gear:'<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
 search:'<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 down:'<path d="m7 10 5 5 5-5"/>',
 star:'<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1 6.2L12 17.3 6.5 20.2l1-6.2L3 9.6l6.2-.9z"/>',
 edit:'<path d="M4 20h4L19 9l-4-4L4 16v4z"/><path d="M13.5 6.5l4 4"/>', trash:'<path d="M4 7h16"/><path d="M10 11v6M14 11v6"/><path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12"/><path d="M9 7V4h6v3"/>', user:'<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>', folder:'<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 copy:'<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
 ext:'<path d="M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V7a1 1 0 0 1 1-1h5"/>',
 x:'<path d="M6 6l12 12M18 6 6 18"/>',
 up:'<path d="M7 17 17 7M9 7h8v8"/>',
 eye:'<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
 grid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 list:'<path d="M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01"/>',
 plus:'<path d="M12 5v14M5 12h14"/>',
 alert:'<path d="M12 9v4M12 17h.01"/><path d="M10.3 3.9 2.4 18a2 2 0 0 0 1.7 3h15.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
 play2:'<path d="M6 4v16l14-8z"/>',
 check:'<path d="m5 12 5 5 9-10"/>',
 bolt:'<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
 shield:'<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.5-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
 sparkle:'<path d="M12 3v4M12 17v4M3 12h4M17 12h4M6 6l2.5 2.5M15.5 15.5 18 18M6 18l2.5-2.5M15.5 8.5 18 6"/>'
};
const ic=(n,c="")=>`<svg class="i ${c}" viewBox="0 0 24 24" aria-hidden="true">${ICON[n]}</svg>`;
function toast(t){document.querySelectorAll(".toast").forEach(x=>x.remove());const d=document.createElement("div");d.className="toast";d.setAttribute("role","status");d.textContent=t;document.body.appendChild(d);setTimeout(()=>d.remove(),2200)}
function copier(t){const ok=()=>toast("Copié");try{navigator.clipboard.writeText(t).then(ok,()=>fallback(t))}catch(e){fallback(t)}}
function fallback(t){const a=document.createElement("textarea");a.value=t;document.body.appendChild(a);a.select();try{document.execCommand("copy");toast("Copié")}catch(e){toast("Sélectionne le texte pour le copier")}a.remove()}
window.copier=copier;
async function post(url,body){
  try{const r=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body||{})});const j=await r.json();if(!j.ok&&j.message)toast(j.message);return j}
  catch(e){toast("Le serveur ne répond pas. Relance l'app Veille Social Media.");return {ok:false}}
}

/* ---------- données ---------- */
let D=null,ALL=[],DATA={A:[],B:[],C:[]},byId={},LMN={},LMF={},COLLS={},MARCHES=[];
const LVL={A:{nom:"Ont percé",un:"A percé",cls:"win",regle:"au moins 5 fois plus de vues que d'habitude"},B:{nom:"Ont marché",un:"A marché",cls:"ok",regle:"1,5 à 5 fois plus de vues que d'habitude"},C:{nom:"N'ont pas marché",un:"N'a pas marché",cls:"low",regle:"moins de 1,5 fois l'habitude"}};
const plat=v=>v.plat==="tiktok"?"TikTok":v.plat==="youtube"?"YouTube":"Instagram";
const hd=v=>"@"+esc(String(v.handle||v.compte).replace(/^@/,""));
const cn=k=>k?(LMN[k]||k):"Pas encore classée";
const thumb=(v,cls="")=>v.th?`<img class="${cls}" src="/miniatures/${encodeURIComponent(v.th)}" alt="" loading="lazy">`:`<div class="noimg ${cls}">${plat(v)}</div>`;
const score=v=>!v.ratio?`<span class="pill n" title="Vues habituelles du compte encore inconnues">${v.manuel?"Ajout manuel":"—"}</span>`:`<span class="pill ${LVL[v.niv].cls}" title="${fx(v.ratio).slice(1)} fois plus de vues que d'habitude sur ce compte">${v.niv==="C"?"":ic("up")}${fx(v.ratio)}</span>`;
let S={marche:null,page:"home",wsOpen:false,lvl:"A",concept:"",plat:"",tri:"ratio",q:"",vue:"grid",coll:null,sel:null,vo:false,lim:60,sTab:"hook",sFacet:"",sLvl:"",sVerif:false,cpF:null,cpMode:"likes",cpOpen:null};
try{const m=localStorage.getItem("vsm-marche");if(m)S.marche=m}catch(e){}
const cur=()=>MARCHES.find(m=>m.id===S.marche)||{nom:"…",couleur:"#888",donnees:false};

async function charger(marche,discret){
  if(!discret)$("#page").innerHTML=`<div class="load">Chargement…</div>`;
  try{
    const r=await fetch("/api/donnees?marche="+encodeURIComponent(marche||S.marche||"jeux"));
    D=await r.json();
  }catch(e){$("#page").innerHTML=`<div class="empty"><div class="big">${ic("alert")}</div><h2>Le serveur ne répond pas</h2><p class="muted">Relance l'app Veille Social Media depuis le bureau.</p></div>`;return}
  S.marche=D.marche;try{localStorage.setItem("vsm-marche",S.marche)}catch(e){}
  MARCHES=D.marches.map(m=>({...m,sub:(m.actif?"":"En pause · ")+(m.videos?fr(m.videos)+" vidéos · "+m.comptes+" comptes":configure(m)?"Configuré · 1re veille en attente":"À configurer"),donnees:m.videos>0}));
  ALL=D.videos;byId=Object.fromEntries(ALL.map(v=>[v.id,v]));
  DATA={A:[],B:[],C:[]};ALL.forEach(v=>DATA[v.niv].push(v));
  ["A","B","C"].forEach(k=>DATA[k].sort((a,b)=>b.ratio-a.ratio));
  LMN=Object.fromEntries(Object.entries(D.concepts).map(([k,v])=>[k,v.nom]));
  LMF=Object.fromEntries(Object.entries(D.concepts).map(([k,v])=>[k,v.desc]));
  COLLS=Object.fromEntries(Object.entries(D.collections).map(([k,v])=>[k,new Set(v)]));
  if(!COLLS.Favoris)COLLS.Favoris=new Set();
  render();
  suivreVeille();
}
let suivi=null;
function suivreVeille(){
  clearTimeout(suivi);
  if(!D||!D.etat.etat.en_cours)return;
  suivi=setTimeout(async()=>{try{const e=await (await fetch("/api/etat")).json();const avant=D.etat.etat.en_cours;D.etat.etat=e.etat;D.etat.prochaine=e.prochaine;if(avant&&!e.etat.en_cours){toast("Veille terminée");charger(S.marche)}else{side();if(S.page==="home"||S.page==="settings")render();suivreVeille()}}catch(err){suivreVeille()}},15000);
}
const PAGES=["home","videos","script","concepts","settings","new"];
function go(p,extra){Object.assign(S,{page:p,lim:60},extra||{});if(location.hash.slice(1)!==p)history.pushState(null,"","#"+p);render();window.scrollTo(0,0)}
window.addEventListener("popstate",()=>{const p=location.hash.slice(1);S.page=PAGES.includes(p)?p:"home";render()});
{const p=location.hash.slice(1);if(PAGES.includes(p))S.page=p;}
window.go=go;

/* ---------- barre latérale ---------- */
function side(){
  const m=cur(),e=D.etat,ig=e.instagram_connecte,ec=e.etat.en_cours;
  const navs=[["home","Accueil","home"],["videos","Vidéos","play"],["script","Banque de script","quote"],["concepts","Concepts","dots"]];
  $("#side").innerHTML=`
  <div class="ws"><button class="wsb" id="wsb" aria-haspopup="menu" aria-expanded="${S.wsOpen}"><span class="av" style="background:${m.couleur}">${esc(m.nom[0])}</span><b>${esc(m.nom)}</b>${ic("down")}</button>
   ${S.wsOpen?`<div class="menu-pop" role="menu"><div class="gt" style="padding-top:4px">Marchés</div>${MARCHES.map(x=>`<button class="mi" role="menuitem" data-m="${esc(x.id)}"><span class="av" style="background:${x.couleur}">${esc(x.nom[0])}</span><span>${esc(x.nom)}<small>${esc(x.sub)}</small></span>${x.id===S.marche?`<span class="ck">${ic("check")}</span>`:""}</button>`).join("")}<div class="sep"></div><button class="mi" role="menuitem" id="addm">${ic("plus")}<span>Nouveau marché</span></button></div>`:""}</div>
  <button class="qs" id="qs">${ic("search")}<span>Rechercher</span><kbd>${/Mac/.test(navigator.platform)?"⌘":"Ctrl"} K</kbd></button>
  ${navs.map(([k,l,i])=>`<button class="nv" data-p="${k}" ${S.page===k&&!(k==="videos"&&S.coll)?'aria-current="page"':""}>${ic(i)}${l}</button>`).join("")}
  ${m.donnees?`<div class="colls"><div class="gt">Collections<button id="addc" aria-label="Nouvelle collection" title="Nouvelle collection">+</button></div>
  ${Object.keys(COLLS).map(c=>`<div class="cr${CMENU===c?" open":""}"><button class="nv" data-c="${esc(c)}" ${S.page==="videos"&&S.coll===c?'aria-current="page"':""}>${ic(c==="Favoris"?"star":"folder")}<span class="cn">${esc(c)}</span><span class="n">${COLLS[c].size||""}</span></button><button class="cm" data-cm="${esc(c)}" aria-label="Options de « ${esc(c)} »" title="Options" aria-haspopup="menu">${ic("more3")}</button></div>`).join("")}</div>`:""}
  <div class="side-bas">
   <button class="nv" data-p="settings" ${S.page==="settings"?'aria-current="page"':""}>${ic("gear")}Réglages${!ig&&e.plateformes.instagram.comptes?'<span class="n"><span class="pt off" title="Instagram non connecté"></span></span>':""}</button>
   ${!m.actif?`<div class="etat"><span class="pt off"></span>Veille en pause pour ce marché</div>`:ec?`<div class="etat"><span class="spin" style="color:var(--accent);width:10px;height:10px"></span>Veille en cours · ${esc(e.etat.etape||"")}</div>`:m.donnees?`<div class="etat"><span class="pt"></span>Veille à jour · prochaine ${esc((e.prochaine||"").replace("demain vers ","demain "))}</div>`:`<div class="etat"><span class="pt off"></span>Première veille à venir</div>`}
  </div>`;
  $("#wsb").onclick=e=>{e.stopPropagation();S.wsOpen=!S.wsOpen;side()};
  document.querySelectorAll("[data-m]").forEach(b=>b.onclick=()=>{S.wsOpen=false;S.sel=null;S.coll=null;S.page="home";$("#drawer-host").innerHTML="";charger(b.dataset.m)});
  const am=$("#addm");if(am)am.onclick=()=>{S.wsOpen=false;go("new")};
  $("#qs").onclick=openPal;
  document.querySelectorAll(".side [data-p]").forEach(b=>b.onclick=()=>go(b.dataset.p,b.dataset.p==="videos"?{coll:null}:{}));
  document.querySelectorAll(".side [data-c]").forEach(b=>b.onclick=()=>go("videos",{coll:b.dataset.c,ctab:"videos",concept:"",plat:"",q:""}));
  const ac=$("#addc");if(ac)ac.onclick=async()=>{let n=2,nom="Nouvelle collection";while(COLLS[nom])nom="Nouvelle collection "+n++;const r=await post("/api/collection",{marche:S.marche,nom});if(r.ok){COLLS[nom]=new Set();side();renommerColl(nom,"side")}};
  document.querySelectorAll(".side [data-cm]").forEach(b=>b.onclick=e=>{e.stopPropagation();menuColl(b.dataset.cm,b)});
}
/* ---------- menu « ⋯ » des collections : renommer, supprimer ---------- */
let CMENU=null;
function fermerMenuColl(){const m=$("#cmenu");if(m)m.remove();if(CMENU!==null){CMENU=null;document.querySelectorAll(".cr.open").forEach(r=>r.classList.remove("open"))}}
function menuColl(nom,ancre){
  const deja=CMENU===nom&&$("#cmenu");fermerMenuColl();if(deja)return;
  CMENU=nom;const row=ancre.closest(".cr");if(row)row.classList.add("open");
  const fav=nom==="Favoris",lieu=ancre.closest(".top")?"top":"side",d=document.createElement("div");
  d.id="cmenu";d.className="menu-pop cmenu";d.setAttribute("role","menu");
  d.innerHTML=`${lieu==="side"?`<button class="mi" role="menuitem" data-a="ouvrir">${ic("folder")}<span>Ouvrir</span></button>`:""}
   <button class="mi" role="menuitem" data-a="ajout">${ic("plus")}<span>Ajout manuel</span></button>
   <button class="mi" role="menuitem" data-a="renommer" ${fav?"disabled":""}>${ic("edit")}<span>Renommer</span></button>
   <div class="sep"></div>
   <button class="mi danger" role="menuitem" data-a="supprimer" ${fav?"disabled":""}>${ic("trash")}<span>Supprimer la collection</span></button>
   ${fav?'<p class="cnote">Favoris est lié à l\'étoile des vidéos : il garde son nom.</p>':""}`;
  document.body.appendChild(d);
  const r=ancre.getBoundingClientRect(),w=d.offsetWidth;
  d.style.top=Math.min(r.bottom+4,innerHeight-d.offsetHeight-8)+"px";
  d.style.left=Math.max(8,Math.min(r.right-w,innerWidth-w-8))+"px";
  d.querySelectorAll("[data-a]").forEach(b=>b.onclick=e=>{e.stopPropagation();const a=b.dataset.a;fermerMenuColl();
    if(a==="ouvrir")go("videos",{coll:nom,ctab:"videos",concept:"",plat:"",q:""});
    else if(a==="ajout")ajoutManuel(nom);
    else if(a==="renommer")renommerColl(nom,lieu);
    else if(a==="supprimer")supprimerColl(nom)});
  const premier=d.querySelector(".mi:not([disabled])");if(premier)premier.focus();
}
document.addEventListener("click",e=>{if(!e.target.closest("#cmenu"))fermerMenuColl()});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&$("#cmenu")){e.stopPropagation();fermerMenuColl()}},true);
addEventListener("resize",fermerMenuColl);addEventListener("scroll",fermerMenuColl,true);

function renommerColl(nom,lieu){
  if(nom==="Favoris")return;
  const inp=document.createElement("input");inp.className="cren";inp.value=nom;inp.maxLength=60;inp.setAttribute("aria-label","Nouveau nom de la collection");
  if(lieu==="top"){const t=$(".top h1 .cn");if(!t)return;t.replaceWith(inp)}
  else{// le champ ne doit pas être dans un bouton : sinon la barre d'espace « clique » sur la ligne
    const b=[...document.querySelectorAll(".side [data-c]")].find(x=>x.dataset.c===nom);if(!b)return;
    const d=document.createElement("div");d.className="nv editing";d.innerHTML=ic("folder");d.appendChild(inp);
    b.closest(".cr").replaceWith(d)}
  inp.focus();inp.select();
  ["click","mousedown","keydown"].forEach(t=>inp.addEventListener(t,e=>e.stopPropagation()));
  let fini=false;
  const finir=async garder=>{if(fini)return;fini=true;const n=inp.value.trim();
    if(!garder||!n||n===nom){side();if(S.page==="videos"&&S.coll===nom)render();return}
    const r=await post("/api/collection/renommer",{marche:S.marche,ancien:nom,nom:n});
    if(r.ok){COLLS=Object.fromEntries(Object.entries(COLLS).map(([k,v])=>[k===nom?r.nom:k,v]));if(S.coll===nom)S.coll=r.nom;if(AJ.coll===nom)AJ.coll=r.nom;toast("Renommée en « "+r.nom+" »")}
    side();if(S.page==="videos")render()};
  inp.onkeydown=e=>{e.stopPropagation();if(e.key==="Enter"){e.preventDefault();finir(true)}else if(e.key==="Escape"){e.preventDefault();finir(false)}};
  inp.onblur=()=>finir(true);
}
async function supprimerColl(nom){
  if(nom==="Favoris")return;
  const n=COLLS[nom]?COLLS[nom].size:0;
  if(!confirm(`Supprimer la collection « ${nom} » ?`+(n?`\n\nLes ${n} vidéo${n>1?"s":""} restent dans la veille, seule la collection disparaît.`:"")))return;
  const r=await post("/api/collection/supprimer",{marche:S.marche,nom});
  if(r.ok){delete COLLS[nom];toast("« "+nom+" » supprimée");if(S.page==="videos"&&S.coll===nom)go("videos",{coll:null});else side()}
}

/* ---------- ajout manuel : onglet « Ajout manuel » d'une collection (vidéos par lien, comptes à suivre) ---------- */
// Résultats gardés d'un rendu à l'autre (le rechargement des données redessine la page).
let AJ={coll:null,vr:"",cr:"",v:"",c:""};
window.ajoutManuel=ajoutManuel;
function ajoutManuel(coll){go("videos",{coll,ctab:"ajout",concept:"",plat:"",q:""})}
function ajoutPage(coll){
  if(AJ.coll!==coll)AJ={coll,vr:"",cr:"",v:"",c:""};
  return `<div class="ajp">
    <section class="case">
     <h3>${ic("play")}Vidéos</h3>
     <p class="muted">Colle des liens TikTok, YouTube ou Instagram, un par ligne. Elles arrivent dans « ${esc(coll)} », avec leur score.</p>
     <textarea id="ajv" rows="6" spellcheck="false" placeholder="https://www.tiktok.com/@compte/video/…&#10;https://youtube.com/shorts/…&#10;https://www.instagram.com/reel/…">${esc(AJ.v)}</textarea>
     <div class="case-a"><button class="btn pri" id="ajvb">${ic("plus")}Ajouter les vidéos</button><span class="muted" id="ajvs"></span></div>
     <div id="ajvr" class="ajr">${AJ.vr}</div>
    </section>
    <section class="case">
     <h3>${ic("user")}Comptes à suivre</h3>
     <p class="muted">Lien du profil, ou « tiktok @pseudo », un par ligne. La veille relève leurs vidéos à sa prochaine passe (${esc(D.etat.prochaine||"vers 12 h")}).</p>
     <textarea id="ajc" rows="6" spellcheck="false" placeholder="https://www.tiktok.com/@compte&#10;https://www.youtube.com/@chaine&#10;instagram pseudo">${esc(AJ.c)}</textarea>
     <div class="case-a"><button class="btn pri" id="ajcb">${ic("plus")}Ajouter les comptes</button><span class="muted" id="ajcs"></span></div>
     <div id="ajcr" class="ajr">${AJ.cr}</div>
    </section></div>`;
}
function ajoutBind(coll){
  $("#ajv").oninput=e=>AJ.v=e.target.value;$("#ajc").oninput=e=>AJ.c=e.target.value;
  const occupe=(b,st,oui,txt)=>{b.disabled=oui;$(st).innerHTML=oui?`<span class="spin"></span>${txt}`:""};
  const lier=()=>document.querySelectorAll("#ajvr [data-ov]").forEach(b=>b.onclick=()=>{if(byId[b.dataset.ov])openVideo(b.dataset.ov)});
  lier();
  $("#ajvb").onclick=async()=>{
    const liens=$("#ajv").value.trim();if(!liens){$("#ajv").focus();return}
    const n=liens.split("\n").filter(l=>l.trim()).length;
    occupe($("#ajvb"),"#ajvs",true,`Lecture de ${n} lien${n>1?"s":""}… quelques secondes`);
    const r=await post("/api/ajout-videos",{marche:S.marche,collection:coll,liens});
    if(!$("#ajvb"))return;occupe($("#ajvb"),"#ajvs",false);
    if(!r.ok)return;
    const bons=r.resultats.filter(x=>x.ok),rates=r.resultats.filter(x=>!x.ok);
    AJ.vr=(bons.length?`<div class="ajh">${bons.length} vidéo${bons.length>1?"s":""} ajoutée${bons.length>1?"s":""} à « ${esc(coll)} »</div><div class="ajv">${bons.map(x=>{const v=x.video;return `<button class="ajc" data-ov="${esc(v.id)}">${thumb(v)}<span class="t">${esc(v.hook)}</span><span class="s">${hd(v)} · ${v.vues!=null?fmt(v.vues)+" vues":"vues inconnues"}</span>${score(v)}${x.message?`<span class="s">${esc(x.message)}</span>`:""}</button>`}).join("")}</div>`:"")
      +rates.map(x=>`<div class="ajerr">${ic("alert")}<span><b>${esc(x.lien)}</b><br>${esc(x.message)}</span></div>`).join("");
    AJ.v=rates.map(x=>x.lien).join("\n");
    if(bons.length){toast(bons.length+" vidéo"+(bons.length>1?"s":"")+" dans « "+coll+" »");await charger(S.marche,true)}
    else{$("#ajvr").innerHTML=AJ.vr;$("#ajv").value=AJ.v;lier()}
  };
  $("#ajcb").onclick=async()=>{
    const comptes=$("#ajc").value.trim();if(!comptes){$("#ajc").focus();return}
    occupe($("#ajcb"),"#ajcs",true,"Ajout…");
    const r=await post("/api/ajout-comptes",{marche:S.marche,comptes});
    if(!$("#ajcb"))return;occupe($("#ajcb"),"#ajcs",false);
    if(!r.ok)return;
    AJ.cr=r.resultats.map(x=>`<div class="${x.ok?"ajok":"ajerr"}">${ic(x.ok?"check":"alert")}<span><b>${esc(x.compte||x.ligne)}</b><br>${esc(x.message)}</span></div>`).join("");
    AJ.c=r.resultats.filter(x=>!x.ok).map(x=>x.ligne).join("\n");
    $("#ajcr").innerHTML=AJ.cr;$("#ajc").value=AJ.c;
    if(r.ajoutes)toast(r.ajoutes+" compte"+(r.ajoutes>1?"s":"")+" ajouté"+(r.ajoutes>1?"s":""));
  };
}

function topbar(titre,crumb,act,coll){$("#top").innerHTML=`<h1>${crumb?`<span class="crumb">${esc(crumb)} / </span>`:""}<span class="cn">${esc(titre)}</span></h1>${coll?`<button class="cm top-cm" data-cm="${esc(coll)}" aria-label="Options de « ${esc(coll)} »" title="Options" aria-haspopup="menu">${ic("more3")}</button>`:""}<div class="act">${act||""}</div>`;
  const b=$("#top [data-cm]");if(b)b.onclick=e=>{e.stopPropagation();menuColl(b.dataset.cm,b)}}

/* ---------- carte vidéo ---------- */
function card(v){
  return `<div class="vc" role="button" tabindex="0" data-v="${esc(v.id)}" aria-selected="${S.sel===v.id}">
   <div class="th">${thumb(v)}<div class="ov"></div><span class="pf">${plat(v)}</span><span class="du">${v.duree?Math.round(v.duree)+" s":""}</span>
    <button class="fv" data-fav="${esc(v.id)}" aria-pressed="${COLLS.Favoris.has(v.id)}" aria-label="Ajouter aux favoris">${ic("star")}</button></div>
   <div class="tx">${esc(v.hook)}</div>
   <div class="mt">${score(v)}<span class="pill n">${ic("eye")}${fmt(v.vues)}</span></div>
   <div class="ac">${hd(v)} · ${esc(cn(v.concept))}</div></div>`;
}
function bindCards(root){
  root.querySelectorAll("[data-v]").forEach(c=>{const o=()=>openVideo(c.dataset.v);c.onclick=o;c.onkeydown=e=>{if(e.key==="Enter"||e.key===" "){e.preventDefault();o()}}});
  root.querySelectorAll("[data-fav]").forEach(b=>b.onclick=e=>{e.stopPropagation();togFav(b.dataset.fav)});
}
async function togFav(id){
  const dans=COLLS.Favoris.has(id);
  const r=await post("/api/collection",{marche:S.marche,nom:"Favoris",video:id,retirer:dans});
  if(!r.ok)return;
  dans?COLLS.Favoris.delete(id):COLLS.Favoris.add(id);
  toast(dans?"Retirée des favoris":"Ajoutée aux favoris");
  document.querySelectorAll(`[data-fav="${CSS.escape(id)}"]`).forEach(b=>b.setAttribute("aria-pressed",!dans));
  side();if(S.sel===id)drawer();if(S.page==="videos"&&S.coll==="Favoris")render();
}

/* ---------- Accueil ---------- */
function home(){
  if(!cur().donnees)return emptyMarket();
  const e=D.etat,v0=e.veilles.find(v=>v.declencheur!=="analyse initiale")||e.veilles[0],af=D.a_faire,ec=e.etat.en_cours;
  topbar("Accueil","",`<button class="btn" id="hl" ${ec?"disabled":""}>${ic("bolt")}${ec?"Veille en cours":"Lancer la veille"}</button>`);
  setTimeout(()=>{if(!cur().actif&&$("#page"))$("#page").insertAdjacentHTML("afterbegin",bandeauPause())});
  const limite=new Date(Date.now()-90*864e5).toISOString().slice(0,10);
  let percees=DATA.A.filter(v=>(v.date||"")>=limite).slice(0,5);
  const recent=percees.length>=3;if(!recent)percees=DATA.A.slice(0,5);
  const tc={};D.analyse.A.forEach(a=>{tc[a.type]=tc[a.type]||{top:0,flop:0};tc[a.type][a.groupe]++});
  const types=Object.entries(tc).map(([t,v])=>({t,...v,pct:Math.round(100*v.top/(v.top+v.flop))})).filter(x=>x.top+x.flop>=8).sort((a,b)=>b.pct-a.pct).slice(0,5);
  const hooks=DATA.A.filter(v=>v.hook_src==="ia"||(v.hook_src==="transcription"&&v.tr==="complete")).slice(0,3);
  const todo=[];
  if(af.a_verifier)todo.push(["a","check",`${af.a_verifier} classements de l'IA à vérifier`,"Concept, accroche, enjeu et foreshadow : dis si c'est juste avant qu'on classe toute la base.","Vérifier","verif"]);
  if(af.instagram)todo.push(["w","alert","Connecter Instagram","Les Reels ne sont plus suivis : clé Apify introuvable.","Voir","settings"]);
  if(af.a_retranscrire)todo.push(["w","alert",`${af.a_retranscrire} vidéos qui ont percé attendent leur transcription complète`,"Elles passent en premier lors des prochaines veilles.","Voir","percees"]);
  if(af.bloquees_youtube)todo.push(["w","alert",`${af.bloquees_youtube} vidéos YouTube bloquées par YouTube`,"YouTube a demandé une connexion pour les télécharger. Elles seront réessayées.","",""]);
  $("#page").innerHTML=`
  ${ec?`<div class="encours"><span class="spin"></span><span>Veille en cours : ${esc(e.etat.etape||"")} ${e.etat.total?`(${e.etat.fait}/${e.etat.total})`:""} ${esc(e.etat.detail||"")}</span></div>`:""}
  <div class="hello"><div><h2>Ce qui marche en ce moment</h2><p>${fr(e.videos_suivies)} vidéos suivies sur ${e.comptes} comptes${v0?` · dernière veille ${new Date(v0.debut).toLocaleDateString("fr-FR",{weekday:"long",day:"numeric",month:"long"})}, ${v0.nouvelles_videos} nouvelles vidéos`:""}</p></div></div>
  <section class="sec"><div class="sec-t"><h2 class="h2">À regarder en premier</h2><p>${recent?"Publiées depuis 3 mois, celles qui ont le plus dépassé l'habitude de leur compte":"Celles qui ont le plus dépassé l'habitude de leur compte"}</p><button class="lnk" onclick="go('videos',{lvl:'A',coll:null,tri:'ratio'})">Tout voir</button></div>
   <div class="row5" id="h-cards">${percees.map(card).join("")}</div></section>
  <div class="cols">
   <section class="sec"><div class="sec-t"><h2 class="h2">Accroches à réutiliser</h2><button class="lnk" onclick="go('script',{sTab:'hook'})">Banque de script</button></div>
    <div class="cbx">${hooks.map(v=>`<div class="li"><div class="grow"><div class="quote">« ${esc(v.hook)} »</div><div class="s" style="margin-top:4px;display:flex;gap:6px;align-items:center;flex-wrap:wrap">${score(v)} ${hd(v)}${v.fam?" · "+esc(v.fam):""}</div></div><button class="btn sm ghost" data-copy="${esc(v.hook)}" aria-label="Copier l'accroche">${ic("copy")}</button></div>`).join("")||`<div class="li muted">Aucune accroche transcrite pour l'instant.</div>`}</div></section>
   <section class="sec"><div class="sec-t"><h2 class="h2">Types d'accroche qui gagnent</h2><button class="lnk" onclick="go('concepts')">Concepts</button></div>
    <div class="cbx">${types.map(x=>`<div class="li"><div class="grow"><div class="t">${esc(D.analyse.AT[x.t]||x.t)}</div><div class="s">${x.top} tops · ${x.flop} flops</div></div><div class="meter"><i style="width:${x.pct}%"></i></div><b style="width:42px;text-align:right">${x.pct} %</b></div>`).join("")||`<div class="li muted">Pas encore de types d'accroche pour ce marché : ils apparaîtront quand l'IA aura classé ses vidéos transcrites. Rien n'est affiché tant que ce n'est pas mesuré.</div>`}</div></section>
  </div>
  ${todo.length?`<section class="sec"><div class="sec-t"><h2 class="h2">À faire</h2></div>
   <div class="cbx todo">${todo.map(([c,i,t,s,b,p])=>`<div class="li"><span class="ic ${c}">${ic(i)}</span><div class="grow"><div class="t">${esc(t)}</div><div class="s">${esc(s)}</div></div>${b?`<button class="btn sm" data-todo="${p}">${b}</button>`:""}</div>`).join("")}</div></section>`:""}`;
  bindCards($("#h-cards"));
  document.querySelectorAll("[data-copy]").forEach(b=>b.onclick=()=>copier(b.dataset.copy));
  document.querySelectorAll("[data-todo]").forEach(b=>b.onclick=()=>{const p=b.dataset.todo;if(p==="verif")go("script",{sTab:"hook",sVerif:true,sFacet:"",sLvl:""});else if(p==="percees")go("videos",{lvl:"A",coll:null});else go(p)});
  const hl=$("#hl");if(hl)hl.onclick=lancer;
}
async function lancer(){const r=await post("/api/lancer");if(r.ok){toast("Veille lancée");D.etat.etat={en_cours:true,etape:"Démarrage"};render();suivreVeille()}}

/* ---------- Vidéos ---------- */
function vlist(){
  const q=norm(S.q);
  const base=S.coll?ALL.filter(v=>COLLS[S.coll].has(v.id)):DATA[S.lvl];
  const l=base.filter(v=>(!S.concept||(S.concept==="_"?!v.concept:v.concept===S.concept))&&(!S.plat||v.plat===S.plat)&&(!q||norm(v.hook+" "+v.compte+" "+v.handle+" "+cn(v.concept)).includes(q)));
  const k={ratio:v=>-v.ratio,vues:v=>-(v.vues||0),date:v=>-new Date(v.date||0)}[S.tri];
  return l.sort((a,b)=>k(a)-k(b));
}
function videos(){
  if(!cur().donnees)return emptyMarket();
  if(S.coll&&!COLLS[S.coll])S.coll=null;
  const onglets=S.coll?`<div class="seg" role="tablist" aria-label="Collection"><button role="tab" aria-pressed="${S.ctab!=="ajout"}" data-ct="videos">${ic("play")}Vidéos<span class="c">${fr(COLLS[S.coll].size)}</span></button><button role="tab" aria-pressed="${S.ctab==="ajout"}" data-ct="ajout">${ic("plus")}Ajout manuel</button></div>`:"";
  if(S.coll&&S.ctab==="ajout"){
    topbar(S.coll,"Collections","",S.coll);
    $("#page").innerHTML=`<div class="bar">${onglets}</div>${ajoutPage(S.coll)}`;
    document.querySelectorAll("[data-ct]").forEach(b=>b.onclick=()=>{S.ctab=b.dataset.ct;render()});
    ajoutBind(S.coll);
    return;
  }
  topbar(S.coll||"Vidéos",S.coll?"Collections":"",`<div class="seg" role="group" aria-label="Affichage"><button aria-pressed="${S.vue==="grid"}" data-vue="grid" aria-label="Cartes">${ic("grid")}</button><button aria-pressed="${S.vue==="list"}" data-vue="list" aria-label="Liste">${ic("list")}</button></div>`,S.coll);
  const base=S.coll?ALL.filter(v=>COLLS[S.coll].has(v.id)):DATA[S.lvl];
  const concepts=[...new Set(base.map(v=>v.concept).filter(Boolean))].sort((a,b)=>cn(a).localeCompare(cn(b)));
  $("#page").innerHTML=`
  <div class="bar">
   ${S.coll?onglets:`<div class="seg" role="tablist" aria-label="Performance">${["A","B","C"].map(k=>`<button role="tab" aria-pressed="${S.lvl===k}" data-lvl="${k}">${LVL[k].nom}<span class="c">${fr(DATA[k].length)}</span></button>`).join("")}</div>`}
   <div class="r">
    <label class="search">${ic("search")}<input id="vq" type="search" placeholder="Chercher…" value="${esc(S.q)}" aria-label="Chercher dans les vidéos"></label>
    <select class="sel" id="fc" aria-label="Concept"><option value="">Tous les concepts</option>${concepts.map(c=>`<option value="${c}" ${S.concept===c?"selected":""}>${esc(cn(c))}</option>`).join("")}<option value="_" ${S.concept==="_"?"selected":""}>Pas encore classées</option></select>
    <select class="sel" id="fp" aria-label="Plateforme"><option value="">Toutes plateformes</option><option value="tiktok" ${S.plat==="tiktok"?"selected":""}>TikTok</option><option value="youtube" ${S.plat==="youtube"?"selected":""}>YouTube</option><option value="instagram" ${S.plat==="instagram"?"selected":""}>Instagram</option></select>
    <select class="sel" id="ft" aria-label="Trier"><option value="ratio" ${S.tri==="ratio"?"selected":""}>Trier : surperformance</option><option value="vues" ${S.tri==="vues"?"selected":""}>Trier : vues</option><option value="date" ${S.tri==="date"?"selected":""}>Trier : plus récentes</option></select>
   </div></div>
  ${S.coll?"":`<p class="muted" style="margin:-6px 0 18px;font-size:13px">${LVL[S.lvl].nom} : ${LVL[S.lvl].regle} sur le compte.${D.etat.en_attente?` ${fr(D.etat.en_attente)} vidéos de moins de 3 jours attendent leur verdict.`:""}</p>`}
  <div id="vbox"></div>`;
  vbox();
  document.querySelectorAll("[data-ct]").forEach(b=>b.onclick=()=>{S.ctab=b.dataset.ct;render()});
  document.querySelectorAll("[data-lvl]").forEach(b=>b.onclick=()=>{S.lvl=b.dataset.lvl;S.concept="";S.lim=60;render()});
  document.querySelectorAll("[data-vue]").forEach(b=>b.onclick=()=>{S.vue=b.dataset.vue;render()});
  $("#vq").oninput=e=>{S.q=e.target.value;S.lim=60;vbox()};
  $("#fc").onchange=e=>{S.concept=e.target.value;S.lim=60;render()};
  $("#fp").onchange=e=>{S.plat=e.target.value;S.lim=60;render()};
  $("#ft").onchange=e=>{S.tri=e.target.value;S.lim=60;render()};
}
function vbox(){
  const tout=vlist(),l=tout.slice(0,S.lim),b=$("#vbox");
  if(!tout.length){b.innerHTML=`<div class="empty"><div class="big">${ic(S.coll?"folder":"search")}</div><h2>${S.coll?"Cette collection est vide":"Aucune vidéo"}</h2><p class="muted">${S.coll?`Colle des liens dans l'onglet « Ajout manuel », ou ouvre une vidéo et choisis « Ajouter à ».</p><p><button class="btn pri" onclick="S.ctab='ajout';render()">${ic("plus")}Ajout manuel</button>`:S.q?`Rien ne contient « ${esc(S.q)} ».`:"Change les filtres pour en voir plus."}</p></div>`;return}
  const plus=tout.length>l.length?`<div class="more"><button class="btn" id="vmore">Afficher ${Math.min(60,tout.length-l.length)} de plus <span class="muted">(${fr(tout.length-l.length)} restantes)</span></button></div>`:"";
  if(S.vue==="grid")b.innerHTML=`<div class="grid">${l.map(card).join("")}</div>${plus}`;
  else b.innerHTML=`<div class="scroll-x"><table class="tbl"><thead><tr><th></th><th>Accroche</th><th>Concept</th><th>Compte</th><th class="num">Vues</th><th class="num">Performance</th></tr></thead><tbody>${l.map(v=>`<tr class="cl" tabindex="0" data-v="${esc(v.id)}" aria-selected="${S.sel===v.id}"><td style="width:46px">${thumb(v,"mini")}</td><td style="min-width:260px"><div style="font-weight:500">${esc(v.hook)}</div></td><td><span class="pill n">${esc(cn(v.concept))}</span></td><td class="muted">${hd(v)} · ${plat(v)}</td><td class="num">${fmt(v.vues)}</td><td class="num">${score(v)}</td></tr>`).join("")}</tbody></table></div>${plus}`;
  bindCards(b);
  const m=$("#vmore");if(m)m.onclick=()=>{S.lim+=60;vbox()};
}

/* ---------- Fiche vidéo ---------- */
const CACHE={};
async function openVideo(id){
  S.sel=id;S.vo=false;drawer();
  document.querySelectorAll("[data-v]").forEach(c=>c.setAttribute("aria-selected",c.dataset.v===id));
  if(!CACHE[id]){try{CACHE[id]=await (await fetch("/api/video?id="+encodeURIComponent(id))).json()}catch(e){CACHE[id]={}}if(S.sel===id)drawer()}
}
window.openVideo=openVideo;
function closeVideo(){S.sel=null;$("#drawer-host").innerHTML="";document.querySelectorAll("[data-v]").forEach(c=>c.setAttribute("aria-selected","false"))}
/* Lecteur intégré : la vidéo se lit dans la fiche, rien n'est téléchargé */
const PLN={tiktok:"TikTok",youtube:"YouTube",instagram:"Instagram"};
function embedUrl(url){
  let m;
  if(m=/tiktok\.com\/.*\/(?:video|photo)\/(\d+)/.exec(url))return {src:"https://www.tiktok.com/embed/v2/"+m[1]+"?lang=fr",k:"tt"};
  if(m=/youtube\.com\/shorts\/([\w-]{6,})/.exec(url)||/[?&]v=([\w-]{6,})/.exec(url)||/youtu\.be\/([\w-]{6,})/.exec(url))return {src:"https://www.youtube.com/embed/"+m[1]+"?rel=0&playsinline=1&modestbranding=1",k:"yt"};
  if(m=/instagram\.com\/(reel|p|tv)\/([\w-]+)/.exec(url))return {src:"https://www.instagram.com/"+(m[1]==="p"?"p":"reel")+"/"+m[2]+"/embed/",k:"ig"};
  return null;
}
function lecteur(v){
  const e=v.url&&embedUrl(v.url);
  if(!e)return `<div class="dtop">${thumb(v)}</div>`;
  return `<div class="player ${e.k}"><iframe src="${esc(e.src)}" title="Lecteur ${esc(PLN[v.plat]||"")}" allow="autoplay; fullscreen; encrypted-media; picture-in-picture; clipboard-write" allowfullscreen referrerpolicy="strict-origin-when-cross-origin" loading="eager"></iframe></div>`;
}
function drawer(){
  const v=byId[S.sel];if(!v){closeVideo();return}
  const x=CACHE[v.id],note=(x&&x.note)||{};
  const memes=v.concept?ALL.filter(y=>y.concept===v.concept&&y.id!==v.id).length:0;
  const nt=s=>esc(s).replace(/⟦non traduit :([^⟧]*)⟧/g,'<span class="nt">non traduit :$1</span>');
  const txt=x?(S.vo?x.texte_vo:x.texte_fr):null;
  const fav=COLLS.Favoris.has(v.id);
  const hdH=`<span class="pill ${LVL[v.niv].cls}">${LVL[v.niv].un}</span><span class="muted" style="font-size:13px">${plat(v)} · ${esc(v.date||"")}</span><span style="margin-left:auto"></span>
    <button class="btn sm ghost" id="dfav" aria-pressed="${fav}">${ic("star")}${fav?"Enregistrée":"Enregistrer"}</button>
    <button class="btn sm ghost" id="dx" aria-label="Fermer">${ic("x")}</button>`;
  const restH=`
    <div class="dtop"><div><h3>${esc(v.hook)}</h3><div class="muted" style="font-size:13px">${hd(v)} · ${fmt(v.abonnes)} abonnés</div>
     <div style="display:flex;gap:8px;margin-top:12px;flex-wrap:wrap"><a class="btn sm" href="${esc(v.url)}" target="_blank" rel="noopener" style="text-decoration:none">${ic("ext")}Ouvrir sur ${PLN[v.plat]||"le site"}</a><button class="btn sm" id="dcp">${ic("copy")}Copier l'accroche</button></div>
     <label class="muted" style="font-size:12.5px;display:flex;gap:6px;align-items:center;margin-top:10px">Ajouter à <select class="sel" id="dcoll" style="height:28px"><option value="">une collection…</option>${Object.keys(COLLS).map(c=>`<option ${COLLS[c].has(v.id)?"disabled":""}>${esc(c)}</option>`).join("")}</select></label></div></div>
    <div class="stats"><div><b>${fx(v.ratio)}</b><span>vs habitude</span></div><div><b>${fmt(v.vues)}</b><span>vues</span></div><div><b>${v.duree?Math.round(v.duree)+" s":"–"}</b><span>durée</span></div><div><b>${fmt(v.likes)}</b><span>likes</span></div><div><b>${fmt(v.part)}</b><span>partages</span></div><div><b>${fmt(v.enr)}</b><span>enregistrements</span></div></div>
    ${v.vo===0?`<div class="note">${ic("alert")}<span>L'IA juge que ce n'est pas une voix off (chanson, dialogue ou texte incohérent). Elle est écartée de la banque de script.</span></div>`:""}
    ${v.mosa?`<img src="/mosaiques/${encodeURIComponent(v.mosa)}" alt="4 images de la vidéo : début, tiers, deux tiers, fin" loading="lazy" style="display:block;width:100%;height:auto;border-radius:8px;margin:14px 0 4px">`:""}
    <dl class="props"><dt>Concept</dt><dd><span class="pill n">${esc(cn(v.concept))}</span>${v.concept_src==="légende"?` <span class="muted" style="font-size:12px">lu dans la légende</span>`:v.concept_src==="visuel"?` <span class="muted" style="font-size:12px">vu dans la vidéo</span>`:""}${memes?` <button class="lnk" id="dmeme">${memes} autre${memes>1?"s":""} →</button>`:""}</dd>
     ${v.hvis?`<dt>Texte à l'écran</dt><dd>${v.ecran?`<div class="cit">« ${esc(v.ecran)} »</div>`:'<span class="muted">aucun</span>'}</dd>
     <dt>Hook visuel</dt><dd>${esc(v.hvis)}</dd>
     <dt>Trame</dt><dd>${esc(v.trame||"")}</dd>`:""}
     <dt>Accroche</dt><dd>${v.fam?esc(v.fam)+(v.typ?` <span class="muted">· ${esc(v.typ)}</span>`:""):`<span class="muted">${v.tr==="aucune"?"pas de transcription":"pas encore classée"}</span>`}</dd>
     ${v.ia&&v.vo!==0?`<dt>Enjeu</dt><dd>${v.enjeu?esc(v.enjeu)+(note.enjeu_citation?`<div class="cit">« ${esc(note.enjeu_citation)} »</div>`:""):'<span class="muted">aucun</span>'}</dd>
     <dt>Foreshadow</dt><dd>${v.fore?esc(v.fore)+(note.foreshadow_citation?`<div class="cit">« ${esc(note.foreshadow_citation)} »</div>`:""):'<span class="muted">aucun</span>'}</dd>`:""}</dl>
    ${v.ia&&v.vo!==0?`<div class="verif"><div style="display:flex;gap:8px;align-items:center">${ic("sparkle")}<b style="font-size:13.5px">Classé par l'IA</b><span class="muted" style="font-size:12.5px">${v.verifie===1?"· tu as validé":v.verifie===-1?"· tu as dit que c'est faux":"· à vérifier"}</span></div>
      <div class="r"><button class="btn sm ${v.verifie===1?"pri":""}" data-ok="1">${ic("check")}C'est juste</button><button class="btn sm ${v.verifie===-1?"pri":""}" data-ok="0">${ic("x")}C'est faux</button></div></div>`:""}
    ${x&&x.photos&&x.photos.length?`<div><div style="display:flex;align-items:center;gap:8px;margin-bottom:8px"><b style="font-size:13.5px">Carrousel photo</b><span class="muted" style="font-size:12.5px">${x.photos.length} photos${x.titre_carrousel?` · « ${esc(x.titre_carrousel)} »`:""}</span></div>
     <div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px">${x.photos.map((p,i)=>`<a href="${esc(p)}" target="_blank" rel="noopener" title="Photo ${i+1}"><img src="${esc(p)}" alt="Photo ${i+1} du carrousel" loading="lazy" style="width:100%;aspect-ratio:3/4;object-fit:cover;border-radius:8px;display:block"></a>`).join("")}</div></div>`:""}
    <div><div style="display:flex;align-items:center;gap:8px;margin-bottom:8px"><b style="font-size:13.5px">Transcription</b><span class="muted" style="font-size:12.5px">${v.tr==="complete"?"complète":v.tr==="debut"?"5 premières secondes":"aucune"}</span>${v.langue&&v.langue!=="fr"&&x&&x.texte_vo?`<div class="seg" style="margin-left:auto"><button aria-pressed="${!S.vo}" data-vo="0">Français</button><button aria-pressed="${S.vo}" data-vo="1">Original</button></div>`:""}</div>
     <div class="tr">${!x?"Chargement…":txt?nt(txt):esc(x.legende?("Légende : "+x.legende):"Pas de voix off transcrite.")}</div>
     ${v.tr!=="complete"&&v.niv==="A"?`<div class="note" style="margin-top:10px">${ic("alert")}<span>Elle a percé : la prochaine veille la transcrit en entier.</span></div>`:""}</div>`;
  const dr=$(".drawer");
  if(dr&&dr.dataset.id===v.id){$("#dhd").innerHTML=hdH;$("#drest").innerHTML=restH}
  else $("#drawer-host").innerHTML=`<aside class="drawer" role="dialog" aria-label="Fiche de la vidéo" data-id="${esc(v.id)}">
   <div class="hd" id="dhd">${hdH}</div>
   <div class="bd">${lecteur(v)}<div id="drest">${restH}</div></div></aside>`;
  $("#dx").onclick=closeVideo;
  $("#dfav").onclick=()=>togFav(v.id);
  $("#dcp").onclick=()=>copier(v.hook);
  $("#dcoll").onchange=async e=>{const c=e.target.value;if(!c)return;const r=await post("/api/collection",{marche:S.marche,nom:c,video:v.id});if(r.ok){COLLS[c].add(v.id);toast("Ajoutée à « "+c+" »");side();drawer()}};
  document.querySelectorAll(".drawer [data-vo]").forEach(b=>b.onclick=()=>{S.vo=b.dataset.vo==="1";drawer()});
  document.querySelectorAll(".drawer [data-ok]").forEach(b=>b.onclick=async()=>{const juste=b.dataset.ok==="1";const r=await post("/api/verifier",{id:v.id,juste});if(r.ok){v.verifie=juste?1:-1;D.a_faire.a_verifier=Math.max(0,D.a_faire.a_verifier-1);toast(juste?"Validé":"Noté comme faux");drawer();if(S.page==="script")script()}});
  const dm=$("#dmeme");if(dm)dm.onclick=()=>{const c=v.concept;closeVideo();go("videos",{coll:null,lvl:v.niv,concept:c,q:""})};
}

/* ---------- Banque de script ---------- */
const STAB={hook:{l:"Accroches",f:"hook",facet:"fam",fl:"Type d'accroche"},enjeu:{l:"Enjeux",f:"enjeu",facet:"concept",fl:"Concept"},fore:{l:"Foreshadow",f:"fore",facet:"concept",fl:"Concept"}};
function script(){
  if(!cur().donnees)return emptyMarket();
  const t=STAB[S.sTab];
  topbar(t.l,"Banque de script");
  const facetVal=v=>t.facet==="fam"?(v.fam||"Pas encore classée"):cn(v.concept);
  let base=ALL.filter(v=>v.vo!==0&&(S.sTab==="hook"?(v.hook_src==="ia"||v.hook_src==="transcription"):v[t.f])&&(!S.sLvl||v.niv===S.sLvl));
  if(S.sVerif)base=base.filter(v=>v.ia&&v.verifie==null);
  const g={};base.forEach(v=>(g[facetVal(v)]=g[facetVal(v)]||[]).push(v));
  const facets=Object.entries(g).map(([k,xs])=>({k,n:xs.length,m:med(xs.map(v=>v.ratio))})).sort((a,b)=>(a.k==="Pas encore classée")-(b.k==="Pas encore classée")||b.m-a.m);
  if(S.sFacet&&!g[S.sFacet])S.sFacet="";
  const tout=base.filter(v=>!S.sFacet||facetVal(v)===S.sFacet).sort((a,b)=>b.ratio-a.ratio),l=tout.slice(0,S.lim);
  const nv=ALL.filter(v=>v.ia&&v.verifie==null&&v.vo!==0).length;
  $("#page").innerHTML=`
  <div class="bar"><div class="seg" role="tablist">${Object.entries(STAB).map(([k,x])=>`<button role="tab" aria-pressed="${S.sTab===k}" data-st="${k}">${x.l}</button>`).join("")}</div>
   <div class="r"><button class="btn ${S.sVerif?"pri":""}" id="sv">${ic("sparkle")}À vérifier${nv?` (${nv})`:""}</button><select class="sel" id="sl" aria-label="Performance"><option value="">Toutes les performances</option>${["A","B","C"].map(k=>`<option value="${k}" ${S.sLvl===k?"selected":""}>${LVL[k].nom}</option>`).join("")}</select></div></div>
  ${S.sVerif?`<p class="muted" style="margin:-6px 0 18px;font-size:13px">Classements faits par l'IA que tu n'as pas encore vérifiés. Ouvre une vidéo et dis si c'est juste : ça règle les consignes avant de classer toute la base.</p>`:""}
  <div class="split">
   <nav class="facets" aria-label="${t.fl}"><div class="ft">${t.fl} · classés par performance</div><button class="fc" aria-pressed="${!S.sFacet}" data-fc="">Tout<small>${fr(base.length)}</small></button>${facets.map(f=>`<button class="fc" aria-pressed="${S.sFacet===f.k}" data-fc="${esc(f.k)}" title="Médiane ${fx(f.m)}"><span>${esc(f.k)}</span><small>${f.n}</small></button>`).join("")}</nav>
   <div>${l.map(v=>`<div class="qc">${thumb(v,"mini")}<div class="body"><div class="q">${esc(v[t.f])}</div><div class="m">${score(v)}<span>${fmt(v.vues)} vues</span><span>·</span><span>${hd(v)}</span><span>·</span><span>${esc(t.facet==="fam"?cn(v.concept):(v.fam||""))}</span>${v.ia&&v.verifie==null?'<span class="pill warn">à vérifier</span>':v.verifie===1?'<span class="pill win">vérifié</span>':""}</div></div><div class="bt"><button class="btn sm" data-copy="${esc(v[t.f])}">${ic("copy")}Copier</button><button class="btn sm ghost" data-open="${esc(v.id)}">${ic("play")}Vidéo</button></div></div>`).join("")||`<div class="empty"><h2>Rien ici</h2><p class="muted">${S.sTab==="hook"?"Aucune accroche transcrite avec ces filtres.":"L'IA n'a encore trouvé aucun "+(S.sTab==="enjeu"?"enjeu":"foreshadow")+" avec ces filtres. Ils apparaîtront au fil du classement."}</p></div>`}
   ${tout.length>l.length?`<div class="more"><button class="btn" id="smore">Afficher plus <span class="muted">(${fr(tout.length-l.length)} restantes)</span></button></div>`:""}</div>
  </div>`;
  document.querySelectorAll("[data-st]").forEach(b=>b.onclick=()=>{S.sTab=b.dataset.st;S.sFacet="";S.lim=60;render()});
  document.querySelectorAll("[data-fc]").forEach(b=>b.onclick=()=>{S.sFacet=b.dataset.fc;S.lim=60;render()});
  document.querySelectorAll("[data-copy]").forEach(b=>b.onclick=()=>copier(b.dataset.copy));
  document.querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>openVideo(b.dataset.open));
  $("#sl").onchange=e=>{S.sLvl=e.target.value;S.lim=60;render()};
  $("#sv").onclick=()=>{S.sVerif=!S.sVerif;S.sFacet="";S.lim=60;render()};
  const m=$("#smore");if(m)m.onclick=()=>{S.lim+=60;script()};
}

/* ---------- Concepts ---------- */
const MODES={likes:"Likes",enr:"Enregistrements",part:"Partages"};
function cstats(){
  const g={};ALL.filter(v=>v.concept).forEach(d=>(g[d.concept]=g[d.concept]||[]).push(d));
  return Object.entries(g).map(([f,xs])=>{const r=xs.map(d=>d.ratio),nc=new Set(xs.map(d=>d.compte)).size;return {f,xs,n:xs.length,nc,m:med(r),p3:Math.round(100*r.filter(q=>q>=3).length/r.length),mv:med(xs.map(d=>d.vues||0)),few:xs.length<5||nc<2}}).sort((a,b)=>(a.few-b.few)||(b.p3-a.p3));
}
function concepts(){
  if(!cur().donnees)return emptyMarket();
  const st=cstats();
  topbar("Concepts","",`<span class="muted" style="font-size:12.5px">${fr(ALL.filter(v=>v.concept).length)} vidéos classées${D.a_faire.non_classees?` · ${fr(D.a_faire.non_classees)} pas encore`:""}</span>`);
  if(!st.length){$("#page").innerHTML=`<div class="empty"><div class="big">${ic("dots")}</div><h2>Pas encore de concepts</h2><p class="muted">Les concepts apparaissent quand l'IA a classé les vidéos transcrites.</p></div>`;return}
  if(!S.cpF||!st.find(x=>x.f===S.cpF))S.cpF=st[0].f;
  const c=st.find(x=>x.f===S.cpF),mx=Math.max(...st.map(x=>x.p3),1);
  const xs=c.xs.slice().sort((a,b)=>b.ratio-a.ratio);
  const proof=[...xs.slice(0,5).map(d=>[d,"A"]),...(xs.length>10?xs.slice(-3).map(d=>[d,"C"]):[])];
  const tc={};D.analyse.A.forEach(a=>{tc[a.type]=tc[a.type]||{top:0,flop:0};tc[a.type][a.groupe]++});
  const types=Object.entries(tc).map(([t,v])=>({t,...v,pct:Math.round(100*v.top/(v.top+v.flop))})).sort((a,b)=>b.pct-a.pct||b.top-a.top);
  const top_=D.analyse.A.filter(a=>a.groupe==="top"),flop=D.analyse.A.filter(a=>a.groupe==="flop");
  const fi=x=>x==null?"–":x.toLocaleString("fr-FR",{maximumFractionDigits:2});
  $("#page").innerHTML=`
  <div class="cgrid">
   <div><div class="sec-t"><h2 class="h2">Classement</h2><p>part des vidéos à 3 fois l'habitude ou plus</p></div>
    <div role="listbox" aria-label="Concepts">${st.map(x=>`<button class="crow${x.few?" few":""}" role="option" aria-pressed="${x.f===S.cpF}" data-cf="${x.f}"><span class="t">${esc(cn(x.f))}</span><span class="x">${x.p3} %</span><span class="s"><span class="meter" style="width:90px"><i style="width:${100*x.p3/mx}%;background:${x.f===S.cpF?"var(--accent)":"var(--win)"}"></i></span>${fr(x.n)} vidéos · ${x.nc} comptes${x.few?" · trop peu pour conclure":""}</span></button>`).join("")}</div></div>
   <div>
    <div class="panel"><div style="display:flex;flex-wrap:wrap;gap:10px;align-items:flex-start"><div style="flex:1;min-width:220px"><h3>${esc(cn(c.f))}</h3><p class="muted" style="margin:4px 0 0;font-size:13px">${esc(LMF[c.f]||"")}</p></div>
      <div class="seg" role="group" aria-label="Axe vertical">${Object.entries(MODES).map(([k,l])=>`<button aria-pressed="${S.cpMode===k}" data-md="${k}">${l}</button>`).join("")}</div></div>
     <div class="big3"><div><b>${c.p3} %</b><span>à 3 × l'habitude ou plus</span></div><div><b>${fx(c.m)}</b><span>médiane vs habitude</span></div><div><b>${fr(Math.round(c.mv))}</b><span>vues médianes</span></div></div>
     <svg id="chart" viewBox="0 0 760 420" role="img" aria-label="Chaque vidéo : vues et ${MODES[S.cpMode].toLowerCase()}"></svg>
     <div class="leg"><span><i style="background:var(--accent)"></i>${esc(cn(c.f))}</span><span><i style="background:var(--dot)"></i>autres concepts</span><span><i style="background:var(--sel)"></i>vidéo choisie</span><span style="margin-left:auto">Clique un point pour voir la vidéo</span></div>
     <div id="cpo"></div></div>
    <section class="sec" style="margin-top:22px"><div class="sec-t"><h2 class="h2">Les vidéos qui le prouvent</h2><p>les 5 meilleures et les 3 moins bonnes</p></div>
     <div class="cbx">${proof.map(([d,k])=>`<div class="li cl" data-open="${esc(d.id)}"><span class="pill ${k==="A"?"win":"low"}" style="width:62px;justify-content:center">${fx(d.ratio)}</span><div class="grow"><div class="t" style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">${esc(d.hook)}</div><div class="s">${hd(d)} · ${fmt(d.vues)} vues · ${plat(d)}</div></div>${ic("ext")}</div>`).join("")}</div></section>
   </div>
  </div>
  ${top_.length&&flop.length?`<section class="sec"><div class="sec-t"><h2 class="h2">Types d'accroche : tops et flops</h2><p>Analyse de ce marché. Un enjeu dans les 3 premières secondes : ${Math.round(100*top_.filter(a=>a.enjeu).length/top_.length)} % des tops, ${Math.round(100*flop.filter(a=>a.enjeu).length/flop.length)} % des flops</p></div>
   <div class="cbx scroll-x"><table class="tbl"><thead><tr><th style="padding-left:14px">Type d'accroche</th><th class="num">Tops</th><th class="num">Flops</th><th>Part de tops</th><th class="num">Partages (indice)</th><th class="num" style="padding-right:14px">Enregistrements (indice)</th></tr></thead><tbody>${types.map(r=>{const p=D.analyse.A.filter(a=>a.type===r.t);return `<tr><td style="padding-left:14px;font-weight:500">${esc(D.analyse.AT[r.t]||r.t)}</td><td class="num">${r.top}</td><td class="num">${r.flop}</td><td><span style="display:flex;gap:8px;align-items:center"><span class="meter"><i style="width:${r.pct}%"></i></span>${r.pct} %</span></td><td class="num">${fi(med(p.map(a=>a.partages_indice).filter(x=>x!=null)))}</td><td class="num" style="padding-right:14px">${fi(med(p.map(a=>a.enregistrements_indice).filter(x=>x!=null)))}</td></tr>`}).join("")}</tbody></table></div></section>`:""}`;
  document.querySelectorAll("[data-cf]").forEach(b=>b.onclick=()=>{S.cpF=b.dataset.cf;S.cpOpen=null;render()});
  document.querySelectorAll("[data-md]").forEach(b=>b.onclick=()=>{S.cpMode=b.dataset.md;render()});
  document.querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>openVideo(b.dataset.open));
  scatter();
  $("#chart").onclick=e=>{const p=e.target.closest("circle");if(!p)return;S.cpOpen=p.dataset.id;scatter()};
}
function scatter(){
  const key=S.cpMode,W=760,H=420,M={l:52,r:16,t:10,b:36};
  const pts=ALL.filter(d=>d.concept&&d[key]!=null&&d.vues);
  if(!pts.length){$("#chart").innerHTML="";return}
  const lx0=0,lx1=Math.ceil(Math.log10(Math.max(...pts.map(d=>d.vues),1000)));
  const ly0=0,ly1=Math.ceil(Math.log10(Math.max(...pts.map(d=>d[key]),100)));
  const X=v=>M.l+(Math.log10(Math.max(v,1))-lx0)/(lx1-lx0)*(W-M.l-M.r);
  const Y=v=>H-M.b-(Math.log10(Math.max(v,1))-ly0)/(ly1-ly0)*(H-M.t-M.b);
  const tk=e=>e>=6?(10**(e-6))+" M":e>=3?(10**(e-3))+" k":String(10**e);
  let g="";
  for(let e=lx0;e<=lx1;e++)g+=`<line class="gl" x1="${X(10**e)}" x2="${X(10**e)}" y1="${M.t}" y2="${H-M.b}"/><text x="${X(10**e)}" y="${H-M.b+16}" text-anchor="${e===lx1?"end":e===lx0?"start":"middle"}">${tk(e)}</text>`;
  for(let e=ly0;e<=ly1;e++)g+=`<line class="gl" x1="${M.l}" x2="${W-M.r}" y1="${Y(10**e)}" y2="${Y(10**e)}"/><text x="${M.l-8}" y="${Y(10**e)+4}" text-anchor="end">${tk(e)}</text>`;
  g+=`<text x="${W-M.r}" y="${H-M.b-6}" text-anchor="end">vues →</text><text x="${M.l+6}" y="${M.t+12}">↑ ${MODES[key].toLowerCase()}</text>`;
  const dot=(d,c)=>`<circle data-id="${esc(d.id)}" cx="${X(d.vues).toFixed(1)}" cy="${Y(d[key]).toFixed(1)}" r="${c==="b"?2.6:c==="h"?4.2:6.5}" fill="${c==="o"?"var(--sel)":c==="h"?"var(--accent)":"var(--dot)"}" fill-opacity="${c==="b"?.7:1}" stroke="var(--surf)" stroke-width="${c==="b"?.4:1.2}" style="cursor:pointer"><title>${hd(d)} · ${fr(d.vues)} vues · ${fr(d[key])} ${MODES[key].toLowerCase()} · ${fx(d.ratio)}</title></circle>`;
  g+=pts.filter(d=>d.concept!==S.cpF&&d.id!==S.cpOpen).map(d=>dot(d,"b")).join("")+pts.filter(d=>d.concept===S.cpF&&d.id!==S.cpOpen).map(d=>dot(d,"h")).join("");
  const o=byId[S.cpOpen];if(o&&o[key]!=null)g+=dot(o,"o");
  $("#chart").innerHTML=g;
  $("#cpo").innerHTML=o?`<div class="li cl" id="cpoo" style="border:1px solid var(--line);border-radius:10px;margin-top:12px">${thumb(o,"mini")}<div class="grow"><div class="t">${esc(o.hook)}</div><div class="s">${hd(o)} · ${esc(cn(o.concept))} · ${fmt(o.vues)} vues · ${fmt(o.likes)} likes · ${fmt(o.enr)} enregistrements · ${fmt(o.part)} partages</div></div>${score(o)}</div>`:"";
  const oo=$("#cpoo");if(oo)oo.onclick=()=>openVideo(o.id);
}

/* ---------- Réglages ---------- */
function bascule(cle,titre,sous){const on=D.reglages[cle]==="1";return `<div class="sw"><div><div style="font-weight:500">${titre}</div>${sous?`<small>${sous}</small>`:""}</div><label class="tg"><input type="checkbox" data-rg="${cle}" ${on?"checked":""} aria-label="${esc(titre)}"><span></span></label></div>`}
function settings(){
  const e=D.etat,ig=e.instagram_connecte,ec=e.etat.en_cours,m=cur();
  topbar("Réglages","",`<button class="btn pri" id="sl2" ${ec?"disabled":""}>${ic("bolt")}${ec?"Veille en cours":"Lancer la veille maintenant"}</button>`);
  const lab=d=>new Date(d).toLocaleString("fr-FR",{weekday:"short",day:"numeric",month:"short",hour:"2-digit",minute:"2-digit"});
  const sv=D.sauvegardes[0];
  $("#page").innerHTML=`
  ${ec?`<div class="encours"><span class="spin"></span><span>Veille en cours : ${esc(e.etat.etape||"")} ${e.etat.total?`(${e.etat.fait}/${e.etat.total})`:""}</span></div>`:""}
  <div class="card"><h3>Sauvegardes</h3><p>Chaque jour, une copie vérifiée de la base est gardée localement. Une destination distante rclone peut être ajoutée dans la configuration.</p>
   <div class="li" style="padding-left:0;padding-right:0"><span class="ic" style="width:28px;height:28px;border-radius:8px;display:grid;place-items:center;background:var(--win-soft);color:var(--win)">${ic("shield")}</span><div class="grow"><div class="t">${sv?`Dernière sauvegarde : ${lab(sv.le)}`:"Pas encore de sauvegarde quotidienne"}</div><div class="s">${sv?`${fr(sv.videos)} vidéos, ${sv.comptes} comptes · intégrité vérifiée · Drive : ${esc(sv.drive)}`:"La première se fait au prochain passage de la veille (toutes les 30 min)."}</div></div><button class="btn sm" id="sbk">Sauvegarder maintenant</button></div>
   ${bascule("sauvegarde_drive","Copie distante rclone","Optionnelle : configurez VEILLE_RCLONE_DESTINATION.")}</div>
  <div class="card"><h3>Classement par l'IA</h3><p>Le provider IA configuré lit chaque transcription et donne le concept, le type d'accroche, l'enjeu et le foreshadow. Chaque enjeu et foreshadow doit citer une phrase réelle de la vidéo, sinon il est rejeté.</p>
   ${bascule("classement_auto","Classer les nouvelles vidéos à chaque veille",D.a_faire.a_verifier?`À activer après avoir vérifié les ${D.a_faire.a_verifier} classements en attente.`:"60 vidéos au plus par veille, environ 1 centime par vidéo.")}</div>
  <div class="card"><h3>Plateformes</h3><p>La veille lit ces plateformes chaque jour.</p>
   ${[["TikTok",true,`${e.plateformes.tiktok.comptes} comptes · ${fr(e.plateformes.tiktok.videos)} vidéos`],["YouTube Shorts",true,`${e.plateformes.youtube.comptes} comptes · ${fr(e.plateformes.youtube.videos)} vidéos`],["Instagram Reels",ig,ig?`${e.plateformes.instagram.comptes} comptes · ${fr(e.plateformes.instagram.videos)} vidéos · via Apify, sans compte Instagram · ${m.plateformes.includes("instagram")?`${dollars(m.depense_instagram)} sur ${dollars(m.budget_instagram_usd)} dépensés ce mois-ci pour ce marché (${fr(m.reels_instagram)} Reels)`:"pas coché pour ce marché"}`:"Clé Apify introuvable : la ranger dans ~/veille-social-media/.apify_token."]].map(([n,o,s])=>`<div class="li" style="padding-left:0;padding-right:0"><span class="pt ${o?"":"off"}"></span><div class="grow"><div class="t">${n}</div><div class="s">${s}</div></div>${o?`<span class="pill win">Connecté</span>`:`<span class="pill warn">Non connecté</span>`}</div>`).join("")}</div>
  <div class="card"><h3>Alertes</h3><p>Une notification sur ton Mac à la fin de la veille.</p>
   ${bascule("alerte_x10","Une vidéo dépasse 10 fois l'habitude de son compte")}</div>
  <div class="card"><h3>Marché « ${esc(m.nom)} »</h3>
   <div class="li" style="padding-left:0;padding-right:0;margin-bottom:14px"><span class="pt ${m.actif?"":"off"}"></span><div class="grow"><div class="t">${m.actif?"Veille active":"Veille en pause"}</div><div class="s">${m.actif?"Chaque jour : recherche de comptes, relevé des vidéos, transcription et classement.":"Plus aucune recherche, aucun relevé, aucune transcription ni dépense pour ce marché. Les vidéos déjà trouvées restent consultables."}</div></div><button class="btn sm ${m.actif?"":"pri"}" id="mpause">${m.actif?"Mettre en pause":"Reprendre la veille"}</button></div>
   <p>Ce que la veille cherche pour ce marché.</p>${marcheForm(m)}</div>
  <div class="card"><h3>Historique de la veille</h3><p>Tous les jours dès ${e.regles.heure} h, ${e.regles.duree / 60} h au maximum, quand le Mac est libre. Prochaine : ${esc(e.prochaine||"en cours")}.</p>
   <div class="scroll-x"><table class="tbl"><thead><tr><th>Passage</th><th>Déclencheur</th><th>Résultat</th><th class="num">Durée</th><th class="num">Nouvelles vidéos</th><th class="num">Jugées</th><th class="num">Transcrites</th><th class="num">Nouveaux comptes</th></tr></thead><tbody>${e.veilles.map(v=>`<tr><td>${lab(v.debut)}</td><td class="muted">${esc(v.declencheur)}</td><td>${v.statut==="terminee"?'<span class="pill win">terminée</span>':v.statut==="en_cours"?'<span class="pill ok">en cours</span>':`<span class="pill warn" title="${esc(v.note||"")}">${esc((v.statut||"").replace("_"," "))}</span>`}</td><td class="num">${v.fin?Math.round((new Date(v.fin)-new Date(v.debut))/60000)+" min":"–"}</td><td class="num">${v.nouvelles_videos}</td><td class="num">${v.videos_analysees}</td><td class="num">${v.transcriptions}</td><td class="num">${v.nouveaux_comptes}</td></tr>`).join("")}</tbody></table></div></div>`;
  bindMarche(m);
  $("#mpause").onclick=()=>pauseMarche(m);
  $("#sl2").onclick=lancer;
  $("#sbk").onclick=async()=>{$("#sbk").disabled=true;$("#sbk").textContent="Sauvegarde…";const r=await post("/api/sauvegarder");if(r.ok){toast("Sauvegarde faite et vérifiée");charger(S.marche)}else{$("#sbk").disabled=false;$("#sbk").textContent="Sauvegarder maintenant"}};
  document.querySelectorAll("[data-rg]").forEach(i=>i.onchange=async()=>{const r=await post("/api/reglage",{cle:i.dataset.rg,valeur:i.checked?"1":"0"});if(r.ok){D.reglages[i.dataset.rg]=i.checked?"1":"0";toast("Enregistré")}else i.checked=!i.checked});
}

/* ---------- Marché : formulaire ---------- */
function marcheForm(m){
  const ex=!!(m&&m.id),p=ex?m.plateformes:["tiktok","youtube"],but=ex?(m.but||"accroches"):"accroches";
  return `<div class="form">
   <label for="nn">Nom du marché<input type="text" id="nn" value="${ex?esc(m.nom):""}" placeholder="Par exemple : Motion design avec voix off"></label>
   <label>Ce que tu cherches surtout<span class="opts">${[["accroches","Des accroches et des scripts"],["concepts","Les concepts qui marchent"],["comptes","Les comptes qui montent"]].map(([k,l],i)=>`<label class="opt" for="r${i}"><input type="radio" name="but" id="r${i}" value="${k}" ${but===k?"checked":""}>${l}</label>`).join("")}</span></label>
   <label>Plateformes<span class="opts">${[["tiktok","TikTok"],["youtube","YouTube Shorts"],["instagram","Instagram Reels"]].map(([k,l])=>`<label class="opt" for="p-${k}"><input type="checkbox" id="p-${k}" value="${k}" data-pf ${p.includes(k)?"checked":""}>${l}</label>`).join("")}</span></label>
   <label for="bi" id="bil" ${p.includes("instagram")?"":"hidden"}>Budget Instagram par mois (en dollars)<small>Instagram passe par Apify, qui coûte environ ${(100*(D.etat.prix_reel||0.0027)).toFixed(2).replace(".",",")} centime par Reel : 1 $ ≈ ${Math.round(1/(D.etat.prix_reel||0.0027))} Reels. Arrivée au budget, la veille arrête Instagram pour ce marché jusqu'au mois suivant. Tous marchés confondus : ${(D.etat.comptes_apify||1)>1?`${D.etat.comptes_apify} comptes gratuits Apify, soit ${5*D.etat.comptes_apify} $ par mois (le suivant prend le relais quand l'un est plein)`:"le compte gratuit Apify offre 5 $ par mois"}.${ex?` Ce mois-ci : ${dollars(m.depense_instagram)} dépensés.`:""}</small><input type="text" inputmode="decimal" id="bi" value="${String(ex&&m.budget_instagram_usd!=null?m.budget_instagram_usd:1).replace(".",",")}" style="max-width:120px"></label>
   <label for="rq">Recherches YouTube pour trouver des comptes<small>Une par ligne. Chaque jour, la veille lance ces recherches et ajoute au plus 12 nouveaux comptes.</small><textarea id="rq" rows="4" placeholder="motion design voiceover #shorts">${ex?esc(m.requetes.join("\n")):""}</textarea></label>
   <label for="kw">Mots-clés du sujet<small>Un par ligne. Un compte trouvé est gardé seulement si au moins un quart de ses vidéos contiennent l'un de ces mots. Vide : tout est gardé.</small><textarea id="kw" rows="3" placeholder="motion design&#10;after effects">${ex?esc(m.mots_cles.join("\n")):""}</textarea></label>
   <label>Langues des voix off<small>Un compte trouvé est écarté si plus de la moitié de ses voix off sont dans une autre langue (dès 3 vidéos transcrites). Rien de coché : toutes les langues.</small><span class="opts">${[["fr","Français"],["en","Anglais"],["de","Allemand"],["es","Espagnol"],["it","Italien"],["pt","Portugais"]].map(([k,l])=>`<label class="opt" for="l-${k}"><input type="checkbox" id="l-${k}" value="${k}" data-lg ${ex&&(m.langues||[]).includes(k)?"checked":""}>${l}</label>`).join("")}</span></label>
   <label for="cp">${ex?"Ajouter des comptes à suivre":"Comptes à suivre"}<small>Un par ligne : lien TikTok, YouTube ou Instagram, ou « tiktok @pseudo ». Facultatif.</small><textarea id="cp" rows="3"></textarea></label>
   <div style="display:flex;gap:8px"><button class="btn pri" id="nok">${ex?"Enregistrer":"Créer le marché"}</button>${ex?"":`<button class="btn" onclick="go('home')">Annuler</button>`}</div></div>`;
}
function bindMarche(m){
  const pi=$("#p-instagram");if(pi)pi.onchange=()=>{$("#bil").hidden=!pi.checked};
  $("#nok").onclick=async()=>{
    const nom=$("#nn").value.trim();if(!nom){$("#nn").focus();toast("Donne un nom au marché");return}
    const body={id:m&&m.id||null,nom,but:(document.querySelector("input[name=but]:checked")||{}).value,plateformes:[...document.querySelectorAll("[data-pf]:checked")].map(i=>i.value),requetes:$("#rq").value,mots_cles:$("#kw").value,langues:[...document.querySelectorAll("[data-lg]:checked")].map(i=>i.value),comptes:$("#cp").value,budget_instagram_usd:$("#bi").value};
    const r=await post("/api/marche",body);
    if(r.ok){toast(m&&m.id?`Enregistré${r.comptes_ajoutes?` · ${r.comptes_ajoutes} comptes ajoutés`:""}`:"Marché créé");S.page=m&&m.id?"settings":"home";charger(r.id)}
  };
}
const dollars=x=>(Math.round((x||0)*100)/100).toLocaleString("fr-FR",{minimumFractionDigits:2,maximumFractionDigits:2})+" $";
function bandeauPause(){return `<div class="note" style="margin-bottom:18px">${ic("alert")}<span>La veille de ce marché est en pause : rien n'est cherché ni dépensé. <a href="#settings" onclick="go('settings');return false" style="color:inherit;font-weight:600">Reprendre dans les réglages</a></span></div>`}
async function pauseMarche(m){
  const actif=!m.actif;
  if(!actif&&!confirm(`Mettre en pause la veille de « ${m.nom} » ? Plus rien ne sera cherché ni dépensé pour ce marché, jusqu'à ce que tu la reprennes.`))return;
  const r=await post("/api/marche-pause",{id:m.id,actif});
  if(r.ok){toast(actif?"Veille reprise":"Veille en pause");charger(m.id)}
}
/* Un marché est configuré dès qu'il a une plateforme et de quoi trouver des comptes (recherches ou comptes ajoutés). */
const configure=m=>!!(m&&m.plateformes&&m.plateformes.length&&((m.requetes&&m.requetes.length)||m.comptes));
function emptyMarket(){
  const m=cur(),e=D.etat,ec=e.etat.en_cours,ok=configure(m);topbar(m.nom);
  const pf=(m.plateformes||[]).map(p=>({tiktok:"TikTok",youtube:"YouTube Shorts",instagram:"Instagram Reels"})[p]).join(", ");
  const etapes=`<div class="steps"><div><b>${m.plateformes&&m.plateformes.length?ic("check"):"1"}</b>Choisir les plateformes</div><div><b>${m.requetes&&m.requetes.length?ic("check"):"2"}</b>Donner des recherches et des mots-clés pour trouver des comptes</div><div><b>${m.comptes?ic("check"):"3"}</b>Ajouter les comptes que tu suis déjà (facultatif)</div><div><b>${ok&&!ec?"…":ok?ic("check"):"4"}</b>${ec?"Première veille en cours":ok?`Première veille en attente${m.actif?` : ${esc(e.prochaine||"bientôt")}`:" (marché en pause)"}`:"Première veille"}</div></div>`;
  const titre=!ok?`La veille de « ${esc(m.nom)} » démarre bientôt`:ec?"Marché configuré · première veille en cours":"Marché configuré · première veille en attente";
  const texte=!ok?`${m.comptes?`${m.comptes} comptes suivis. `:""}Choisis les plateformes et donne des recherches ou des comptes : la veille fera le reste chaque jour dès 12 h.`
    :`${m.comptes?`${fr(m.comptes)} comptes suivis`:"Aucun compte pour l'instant"}${m.requetes&&m.requetes.length?` · ${m.requetes.length} recherches YouTube`:""} · ${pf}. ${m.actif?(ec?"La veille relève leurs vidéos en ce moment.":`La prochaine veille (${esc(e.prochaine||"tous les jours dès 12 h")}) relèvera leurs vidéos.`)+" Les vidéos qui marchent apparaîtront ici, classées par concept et par accroche.":"La veille de ce marché est en pause : rien ne sera relevé tant que tu ne la reprends pas."}`;
  $("#page").innerHTML=(m.actif?"":bandeauPause())+`<div class="empty"><div class="big">${ic(ok?"check":"bolt")}</div><h2>${titre}</h2><p class="muted">${texte}</p>${etapes}
   <button class="btn ${ok?"":"pri"}" onclick="go('settings')">${ok?"Modifier le marché":"Régler ce marché"}</button></div>`;
}
function nouveau(){topbar("Nouveau marché");$("#page").innerHTML=`<p class="muted" style="margin:0 0 18px">Un marché a sa propre veille, ses comptes et ses concepts.</p>`+marcheForm(null);bindMarche(null)}

/* ---------- Palette ⌘K ---------- */
let pal={i:0,res:[],rec:[]};
function palItems(){
  const it=[["Accueil","home"],["Vidéos","videos"],["Banque de script","script"],["Concepts","concepts"],["Réglages","settings"]].map(([t,p])=>({g:"Aller à",t,ic:"home",run:()=>go(p,p==="videos"?{coll:null}:{})}));
  it.push({g:"Actions",t:"Lancer la veille maintenant",ic:"bolt",run:lancer},{g:"Actions",t:"Créer un marché",ic:"plus",run:()=>go("new")},{g:"Actions",t:"Vérifier les classements de l'IA",ic:"sparkle",run:()=>go("script",{sTab:"hook",sVerif:true})});
  MARCHES.forEach(m=>it.push({g:"Marchés",t:m.nom,s:m.sub,ic:"folder",run:()=>{S.page="home";charger(m.id)}}));
  Object.keys(COLLS).forEach(c=>it.push({g:"Collections",t:c,s:COLLS[c].size+" vidéos",ic:"star",run:()=>go("videos",{coll:c})}));
  Object.entries(LMN).forEach(([f,l])=>it.push({g:"Concepts",t:l,ic:"dots",run:()=>go("concepts",{cpF:f})}));
  ALL.forEach(v=>{if(v.hook_src!=="aucun")it.push({g:"Vidéos",t:v.hook,s:fx(v.ratio)+" · "+String(v.handle||v.compte).replace(/^@/,"@"),k:v.compte+" "+v.handle,ic:"play",run:()=>openVideo(v.id)})});
  return it;
}
function openPal(){
  if($(".pal-f")||!D)return;
  const f=document.createElement("div");f.className="pal-f";
  f.innerHTML=`<div class="pal" role="dialog" aria-label="Rechercher"><div class="in">${ic("search")}<input id="pq" placeholder="Une page, une vidéo, une accroche, un concept…" autocomplete="off" aria-label="Rechercher"></div><ul id="pl" role="listbox"></ul><div class="ft"><span><kbd>↑</kbd> <kbd>↓</kbd> choisir</span><span><kbd>Entrée</kbd> ouvrir</span><span><kbd>Échap</kbd> fermer</span></div></div>`;
  document.body.appendChild(f);f.onclick=e=>{if(e.target===f)closePal()};
  const q=$("#pq");q.focus();q.oninput=()=>{pal.i=0;palDraw()};
  q.onkeydown=e=>{if(e.key==="ArrowDown"){e.preventDefault();pal.i=Math.min(pal.i+1,pal.res.length-1);palDraw()}else if(e.key==="ArrowUp"){e.preventDefault();pal.i=Math.max(pal.i-1,0);palDraw()}else if(e.key==="Enter"){e.preventDefault();palRun(pal.i)}else if(e.key==="Escape")closePal()};
  palDraw();
}
window.openPal=openPal;
function closePal(){const f=$(".pal-f");if(f)f.remove()}
function palRun(i){const r=pal.res[i];if(!r)return;pal.rec=[r,...pal.rec.filter(x=>x.t!==r.t)].slice(0,4);closePal();r.run()}
function palDraw(){
  const q=norm($("#pq").value),all=palItems();
  pal.res=q?all.filter(x=>norm(x.t+" "+(x.s||"")+" "+(x.k||"")).includes(q)).slice(0,24):[...pal.rec.map(r=>({...r,g:"Récents"})),...all.filter(x=>x.g==="Aller à"||x.g==="Actions")];
  let g="",h="";pal.res.forEach((r,i)=>{if(r.g!==g){g=r.g;h+=`<li class="g">${esc(g)}</li>`}h+=`<li class="it" role="option" data-i="${i}" aria-selected="${i===pal.i}">${ic(r.ic)}<span>${esc(r.t)}</span>${r.s?`<small>${esc(r.s)}</small>`:""}</li>`});
  $("#pl").innerHTML=h||`<li class="g">Rien ne correspond.</li>`;
  $("#pl").querySelectorAll(".it").forEach(li=>{li.onclick=()=>palRun(+li.dataset.i);li.onmousemove=()=>{if(pal.i!==+li.dataset.i){pal.i=+li.dataset.i;palDraw()}}});
  const s=$("#pl [aria-selected='true']");if(s)s.scrollIntoView({block:"nearest"});
}
document.addEventListener("keydown",e=>{
  const typing=/INPUT|TEXTAREA|SELECT/.test((document.activeElement||{}).tagName||"");
  if((e.metaKey||e.ctrlKey)&&e.key.toLowerCase()==="k"){e.preventDefault();$(".pal-f")?closePal():openPal()}
  else if(e.key==="/"&&!typing){e.preventDefault();openPal()}
  else if(e.key==="Escape"&&!$(".pal-f")&&S.sel)closeVideo();
});
document.addEventListener("click",e=>{if(S.wsOpen&&!e.target.closest(".ws")){S.wsOpen=false;side()}});

/* ---------- rendu ---------- */
function render(){
  if(!D)return;
  side();
  ({home,videos,script,concepts,settings,new:nouveau})[S.page]();
  if(S.sel)drawer();
}
charger(S.marche);
