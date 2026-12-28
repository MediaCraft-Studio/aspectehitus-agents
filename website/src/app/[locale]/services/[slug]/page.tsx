import Link from "next/link";
import {notFound} from "next/navigation";
import type {Metadata} from "next";
import {isLocale,locales} from "@/lib/content";
import {getServiceCopy,serviceSlugs} from "@/lib/service-content";

export async function generateMetadata({params}:{params:Promise<{locale:string;slug:string}>}):Promise<Metadata>{
 const {locale,slug}=await params;
 if(!isLocale(locale)||!serviceSlugs.includes(slug as typeof serviceSlugs[number]))return {};
 const t=getServiceCopy(locale,slug as typeof serviceSlugs[number]);
 return {title:`${t.title} — Aspectehitus OÜ`,description:t.intro};
}
export function generateStaticParams(){
 return locales.flatMap(locale=>serviceSlugs.map(slug=>({locale,slug})));
}

export default async function ServicePage({params}:{params:Promise<{locale:string;slug:string}>}){
 const {locale,slug}=await params;
 if(!isLocale(locale)||!serviceSlugs.includes(slug as typeof serviceSlugs[number]))notFound();
 const t=getServiceCopy(locale,slug as typeof serviceSlugs[number]);
 return <main className="service-page">
  <header className="header"><Link className="brand" href={`/${locale}`}><b>A<span>.</span></b><strong>ASPECTEHITUS<small>OÜ · ESTONIA</small></strong></Link>
   <nav><Link href={`/${locale}#services`}>{t.back}</Link><Link href={`/${locale}#about`}>{locale==="ru"?"О компании":locale==="et"?"Ettevõttest":"About"}</Link><Link href={`/${locale}#contact`}>{locale==="ru"?"Контакты":locale==="et"?"Kontakt":"Contact"}</Link></nav>
   <div className="right"><div className="langs">{locales.map(l=><Link className={locale===l?"active":""} key={l} href={`/${l}/services/${slug}`}>{l.toUpperCase()}</Link>)}</div><Link className="small-cta" href={`/${locale}#contact`}>{t.cta} ↗</Link></div>
  </header>
  <section className="service-hero"><div className="grid"/><div className="service-hero-inner"><p className="eyebrow">— {t.eyebrow}</p><h1>{t.title}</h1><p className="lead">{t.intro}</p><Link className="button" href={`/${locale}#contact`}>{t.cta} ↗</Link></div><div className="hero-orb"/></section>
  <section className="section service-detail-grid"><div><p className="eyebrow dark">— 01</p><h2>{t.scopeTitle}</h2></div><ul>{t.scope.map(item=><li key={item}>{item}</li>)}</ul></section>
  <section className="service-process"><div><p className="eyebrow">— 02</p><h2>{t.processTitle}</h2><ol>{t.process.map(item=><li key={item}>{item}</li>)}</ol><p className="service-note">{t.note}</p><Link className="button" href={`/${locale}#contact`}>{t.cta} ↗</Link></div><div className="service-mark"><span>ASPECTEHITUS OÜ</span><b>A<span>.</span></b></div></section>
  <footer><Link className="brand" href={`/${locale}`}><b>A<span>.</span></b><strong>ASPECTEHITUS<small>OÜ · ESTONIA</small></strong></Link><p>{t.back}</p><div>{locales.map(l=><Link key={l} href={`/${l}/services/${slug}`}>{l.toUpperCase()}</Link>)}</div><small>© {new Date().getFullYear()} ASPECTEHITUS OÜ</small></footer>
 </main>;
}
