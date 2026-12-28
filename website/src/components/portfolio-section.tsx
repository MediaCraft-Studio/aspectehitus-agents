"use client";

import {useMemo,useState} from "react";
import type {Locale} from "@/lib/content";

type Project = {
 id:string;
 title:Record<Locale,string>;
 city:string;
 service:Record<Locale,string>;
 serviceKey:string;
 summary:Record<Locale,string>;
 cover:string;
 approved:boolean;
};

const projects:Project[]=[];

const copy={
 ru:{eyebrow:"Портфолио",title:"Работы компании",intro:"Здесь будут опубликованы подтверждённые проекты Aspectehitus. Каждый материал проходит проверку прав на использование фотографий и утверждение перед публикацией.",all:"Все работы",emptyTitle:"Портфолио готовится к публикации",emptyText:"Пока нет проектов, прошедших проверку и утверждение. Мы не размещаем чужие или демонстрационные фотографии вместо реальных объектов.",city:"Город",service:"Услуга",approved:"Проверено и утверждено"},
 et:{eyebrow:"Portfoolio",title:"Ettevõtte tööd",intro:"Siin avaldatakse Aspectehituse kinnitatud projektid. Iga materjali puhul kontrollitakse fotode kasutusõigusi ning sisu kinnitatakse enne avaldamist.",all:"Kõik tööd",emptyTitle:"Portfoolio on ettevalmistamisel",emptyText:"Praegu ei ole veel projekte, mis oleksid kontrollitud ja avaldamiseks kinnitatud. Me ei kasuta pärisobjektide asemel võõraid ega näidisfotosid.",city:"Linn",service:"Teenus",approved:"Kontrollitud ja kinnitatud"},
 en:{eyebrow:"Portfolio",title:"Company projects",intro:"Approved Aspectehitus projects will appear here. Every item goes through a photo usage-rights check and approval before publication.",all:"All work",emptyTitle:"Portfolio is being prepared",emptyText:"There are currently no projects that have completed review and approval. We do not use unrelated or demo photos in place of real projects.",city:"City",service:"Service",approved:"Reviewed and approved"}
} satisfies Record<Locale,Record<string,string>>;

export default function PortfolioSection({locale}:{locale:Locale}){
 const t=copy[locale];
 const [service,setService]=useState("all");
 const [city,setCity]=useState("all");
 const approvedProjects=useMemo(()=>projects.filter(p=>p.approved),[]);
 const services=useMemo(()=>Array.from(new Map(approvedProjects.map(p=>[p.serviceKey,p.service[locale]])).entries()),[approvedProjects,locale]);
 const cities=useMemo(()=>Array.from(new Set(approvedProjects.map(p=>p.city))),[approvedProjects]);
 const filtered=approvedProjects.filter(p=>(service==="all"||p.serviceKey===service)&&(city==="all"||p.city===city));
 return <section className="section portfolio-section" id="portfolio">
  <div className="section-top"><div><p className="eyebrow dark">— {t.eyebrow}</p><h2>{t.title}</h2></div><p className="muted">{t.intro}</p></div>
  {approvedProjects.length>0?<><div className="portfolio-filters">
   <label>{t.service}<select value={service} onChange={e=>setService(e.target.value)}><option value="all">{t.all}</option>{services.map(([key,label])=><option key={key} value={key}>{label}</option>)}</select></label>
   <label>{t.city}<select value={city} onChange={e=>setCity(e.target.value)}><option value="all">{t.all}</option>{cities.map(item=><option key={item} value={item}>{item}</option>)}</select></label>
  </div><div className="portfolio-grid">{filtered.map(project=><article className="portfolio-card" key={project.id}><div className="portfolio-photo"><img src={project.cover} alt={project.title[locale]}/><span>{t.approved}</span></div><div className="portfolio-card-copy"><small>{project.city} · {project.service[locale]}</small><h3>{project.title[locale]}</h3><p>{project.summary[locale]}</p></div></article>)}</div></>:<div className="portfolio-empty"><div className="portfolio-empty-mark">A<span>.</span></div><div><span>{t.approved}</span><h3>{t.emptyTitle}</h3><p>{t.emptyText}</p></div></div>}
 </section>;
}
