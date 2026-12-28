import Link from "next/link";
import {notFound} from "next/navigation";
import {content,isLocale,locales} from "@/lib/content";
import {serviceSlugs} from "@/lib/service-content";
import type {Metadata} from "next";
import PortfolioSection from "@/components/portfolio-section";
export function generateStaticParams(){return locales.map(locale=>({locale}))}
export async function generateMetadata({params}:{params:Promise<{locale:string}>}):Promise<Metadata>{
 const {locale}=await params;
 if(!isLocale(locale))return {};
 const descriptions={ru:"Укладка тротуарной плитки, бордюры, асфальтирование и благоустройство в Эстонии.",et:"Sillutiskivide paigaldus, äärekivid, asfalteerimine ja heakorratööd Eestis.",en:"Paving, kerb installation, asphalt works and landscaping in Estonia."};
 const titles={ru:"Aspectehitus OÜ — строительство и благоустройство",et:"Aspectehitus OÜ — ehitus ja heakorratööd",en:"Aspectehitus OÜ — construction and landscaping"};
 return {title:titles[locale],description:descriptions[locale]};
}
export default async function Page({params}:{params:Promise<{locale:string}>}){
 const {locale}=await params;if(!isLocale(locale))notFound();const t=content[locale];
 return <main>
 <header className="header"><Link className="brand" href={`/${locale}`}><b>A<span>.</span></b><strong>ASPECTEHITUS<small>OÜ · ESTONIA</small></strong></Link>
 <nav>{t.nav.map((x,i)=><a key={x} href={["#services","#materials","#portfolio","#equipment","#about","#faq","#contact"][i]}>{x}</a>)}</nav>
 <div className="right"><div className="langs">{locales.map(l=><Link className={locale===l?"active":""} key={l} href={`/${l}`}>{l.toUpperCase()}</Link>)}</div><a className="small-cta" href="#contact">{t.cta} ↗</a></div></header>
 <section className="hero"><div className="hero-image"><img src="https://images.unsplash.com/photo-1772852331753-fc11e83a7288?auto=format&fit=crop&w=1800&q=82" alt="" fetchPriority="high"/></div><div className="grid"/><div className="hero-inner"><p className="eyebrow">— {t.eyebrow}</p><h1>{t.title}</h1><p className="lead">{t.intro}</p><div className="actions"><a className="button" href="#contact">{t.cta} ↗</a><a href="#services" className="more">{t.more} ↓</a></div></div><div className="hero-orb"/><div className="hero-foot"><span>01 / 03</span><span>ASPECTEHITUS OÜ</span><span>ESTONIA</span></div></section>
 <section className="section" id="services"><div className="section-top"><div><p className="eyebrow dark">— {t.services}</p><h2>{t.servicesTitle}</h2></div><p className="muted">ASPECTEHITUS OÜ · ESTONIA</p></div><div className="cards">{t.list.map(([n,title,desc],i)=><Link className={i<2?"service featured":"service"} key={n} href={`/${locale}/services/${serviceSlugs[i]}`}><span>{n}</span><div><h3>{title}</h3><p>{desc}</p></div><b>↗</b></Link>)}</div></section>
 <section className="materials section" id="materials"><div><p className="eyebrow dark">— {t.materials}</p><h2>{t.materialsTitle}</h2><p>{t.materialsText}</p><a className="button" href="#contact">{t.cta} ↗</a></div><div className="materials-note"><span>ASPECTEHITUS OÜ</span><b>{t.materialsNote}</b></div></section>
 <section className="about section" id="about"><div className="visual"><img src="https://images.unsplash.com/photo-1793286528958-f11858e55856?auto=format&fit=crop&w=1200&q=78" alt="" loading="lazy"/><span>{t.aboutVisualLabel}</span></div><div><p className="eyebrow">— ASPECTEHITUS OÜ</p><h2>{t.about}</h2><p>{t.aboutText}</p><div className="region"><b>{t.region}</b><span>{t.regionText}</span></div></div></section>
 <PortfolioSection locale={locale}/>
 <section className="equipment section" id="equipment"><div><p className="eyebrow dark">— ASPECTEHITUS OÜ</p><h2>{t.equipment}</h2><p>{t.equipmentIntro}</p></div><div className="equip-list">{t.equipmentItems.map((item,i)=><span key={item}>{String(i+1).padStart(2,"0")}　{item}</span>)}</div><div className="equipment-photo"><img src="https://images.unsplash.com/photo-1603816885871-c122a9ff8d40?auto=format&fit=crop&w=1000&q=78" alt="" loading="lazy"/></div></section>
 <section className="faq section" id="faq"><div><p className="eyebrow dark">— {t.faqEyebrow}</p><h2>{t.faqTitle}</h2></div><div className="faq-list">{t.faq.map(([question,answer])=><details key={question}><summary>{question}</summary><p>{answer}</p></details>)}</div></section>\n <section className="contact section" id="contact"><div><p className="eyebrow">— {t.contactEyebrow}</p><h2>{t.contact}</h2><p>{t.contactText}</p></div><form><label>{t.name}<input required name="name"/></label><label>{t.phone}<input required name="phone" type="tel"/></label><label>{t.email}<input name="email" type="email"/></label><label>{t.message}<textarea name="message" rows={3}/></label><button type="button" disabled>{t.send} ↗</button><small>{t.formNote}</small></form></section>
 <footer><Link className="brand" href={`/${locale}`}><b>A<span>.</span></b><strong>ASPECTEHITUS<small>OÜ · ESTONIA</small></strong></Link><p>{t.footer}</p><div>{locales.map(l=><Link key={l} href={`/${l}`}>{l.toUpperCase()}</Link>)}</div><small>© {new Date().getFullYear()} ASPECTEHITUS OÜ</small></footer>
 </main>
}
