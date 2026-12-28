"use client";

import type {Locale} from "@/lib/content";

const demoImages=[
 {id:"paving",src:"https://images.unsplash.com/photo-1793286528958-f11858e55856?auto=format&fit=crop&w=1400&q=78",alt:"Construction worker laying stone pavers",kind:{ru:"Тротуарная плитка",et:"Sillutiskivid",en:"Paving"},title:{ru:"Укладка плиточного покрытия",et:"Sillutiskatte paigaldamine",en:"Paving installation"},description:{ru:"Иллюстрация процесса укладки плитки. Это демонстрационное фото, не объект Aspectehitus.",et:"Sillutiskivide paigaldamise protsessi illustratsioon. See on näidisfoto, mitte Aspectehituse objekt.",en:"An illustrative paving installation scene. This is a demo image, not an Aspectehitus project."}},
 {id:"asphalt",src:"https://images.unsplash.com/photo-1772852340517-b11ec88979fc?auto=format&fit=crop&w=1400&q=78",alt:"Road construction crew operating asphalt paving machinery",kind:{ru:"Асфальтирование",et:"Asfalteerimine",en:"Asphalt works"},title:{ru:"Устройство асфальтового покрытия",et:"Asfaltkatte rajamine",en:"Asphalt surfacing"},description:{ru:"Иллюстрация дорожных работ. Это демонстрационное фото, не объект Aspectehitus.",et:"Teetööde illustratsioon. See on näidisfoto, mitte Aspectehituse objekt.",en:"An illustrative roadworks scene. This is a demo image, not an Aspectehitus project."}},
 {id:"equipment",src:"https://images.unsplash.com/photo-1603816885871-c122a9ff8d40?auto=format&fit=crop&w=1400&q=78",alt:"Heavy construction machinery at a work site",kind:{ru:"Техника",et:"Tehnika",en:"Equipment"},title:{ru:"Техника на строительной площадке",et:"Ehitusmasinad töömaal",en:"Construction equipment on site"},description:{ru:"Иллюстрация строительной техники. Это демонстрационное фото, не техника компании.",et:"Ehitusmasinate illustratsioon. See on näidisfoto, mitte ettevõtte tehnika.",en:"An illustrative equipment photo. This is not company-owned machinery."}}
] as const;

const copy={
 ru:{eyebrow:"Портфолио · визуальный макет",title:"Так может выглядеть галерея работ",intro:"Для демонстрации дизайна временно используются иллюстративные фотографии. Это не выполненные проекты Aspectehitus. Перед публикацией они будут заменены собственными фотографиями с подтверждёнными правами.",demo:"Демонстрационное изображение",notice:"ПРИМЕРЫ ДИЗАЙНА — НЕ ПОРТФОЛИО КОМПАНИИ"},
 et:{eyebrow:"Portfoolio · kujunduse näidis",title:"Nii võib tööde galerii välja näha",intro:"Kujunduse näitamiseks kasutame ajutiselt illustratiivseid fotosid. Need ei kujuta Aspectehituse tehtud töid. Enne avaldamist asendatakse need ettevõtte enda fotodega, mille kasutusõigused on kinnitatud.",demo:"Näidisfoto",notice:"KUJUNDUSE NÄIDISED — MITTE ETTEVÕTTE PORTFOOLIO"},
 en:{eyebrow:"Portfolio · design preview",title:"A preview of the project gallery",intro:"Temporary illustrative photos are used to demonstrate the design. They are not completed Aspectehitus projects. Before publication, they will be replaced with company photos with confirmed usage rights.",demo:"Demo image",notice:"DESIGN PREVIEW — NOT COMPANY PROJECTS"}
} satisfies Record<Locale,Record<string,string>>;

export default function PortfolioSection({locale}:{locale:Locale}){
 const t=copy[locale];
 return <section className="section portfolio-section" id="portfolio">
  <div className="section-top"><div><p className="eyebrow dark">— {t.eyebrow}</p><h2>{t.title}</h2></div><p className="muted">{t.intro}</p></div>
  <div className="portfolio-demo-notice">{t.notice}</div>
  <div className="portfolio-grid">{demoImages.map(item=><article className="portfolio-card" key={item.id}>
   <div className="portfolio-photo"><img src={item.src} alt={item.alt} loading="lazy"/><span>{t.demo}</span></div>
   <div className="portfolio-card-copy"><small>{item.kind[locale]}</small><h3>{item.title[locale]}</h3><p>{item.description[locale]}</p></div>
  </article>)}</div>
 </section>;
}
