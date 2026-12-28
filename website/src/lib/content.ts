export const locales = ["ru", "et", "en"] as const;
export type Locale = (typeof locales)[number];

const ru = {
  nav:["Услуги","Материалы","Портфолио","Техника","О компании","FAQ","Контакты"],
  materials:"Материалы",materialsTitle:"Подбор материалов под задачу",materialsText:"Состав материалов и объёмы уточняются при подготовке расчёта для конкретного объекта. Публичный прайс-лист пока не размещаем.",materialsNote:"Каталог будет пополняться по мере подтверждения ассортимента и характеристик.",
  eyebrow:"Строительство · благоустройство · Эстония",
  title:"Пространства, в которых всё на своём месте.",
  intro:"Укладка тротуарной плитки, установка бордюров, асфальтирование и благоустройство территорий.",
  cta:"Заказать расчёт", more:"Посмотреть услуги",
  services:"Наши услуги", servicesTitle:"Работы, которые создают основу",
  list:[["01","Тротуарная плитка","Устройство покрытий для дворов, дорожек и общественных пространств."],["02","Бордюры","Установка дорожных и садовых бордюров с подготовкой основания."],["03","Асфальтирование","Устройство и обновление асфальтовых покрытий."],["04","Подготовка оснований","Подготовительные земляные и строительные работы."],["05","Благоустройство","Комплексное обустройство прилегающих территорий."],["06","Зимнее обслуживание","Сезонная уборка снега на территориях и парковках."]],
  aboutVisualLabel:"НАДЁЖНАЯ ОСНОВА ДЛЯ КАЖДОГО ПРОЕКТА",about:"Практичный подход. Аккуратное исполнение.", aboutText:"Выполняем строительные и благоустроительные работы в Эстонии. Основное внимание — подготовке основания, качеству укладки и порядку на объекте.",
  region:"Работаем по Эстонии", regionText:"Особое внимание — Ида-Вирумаа и соседним регионам: Нарва, Йыхви, Силламяэ и Кохтла-Ярве.",
  portfolio:"Наши работы", portfolioText:"Портфолио будет наполняться проверенными фотографиями после подтверждения прав на публикацию.",
  equipment:"Техника для выполнения работ",equipmentIntro:"Используемая техника подбирается с учётом вида и условий работ.",equipmentItems:["Асфальтоукладчик","Тракторы","Bobcat","Дорожный каток","Погрузчики"],faqEyebrow:"Частые вопросы",contactEyebrow:"Контакты", contact:"Расскажите, что нужно сделать", contactText:"Оставьте контактный номер — обсудим задачу и подготовим расчёт.",
  name:"Ваше имя", phone:"Телефон", email:"Email (необязательно)", message:"Кратко опишите задачу", send:"Подготовить заявку",
  formNote:"Форма пока демонстрационная. Безопасная отправка заявок будет подключена следующим этапом.",
  faqTitle:"Частые вопросы",faq:[["В каких регионах вы работаете?","Работаем по Эстонии, особое внимание уделяем Ида-Вирумаа и соседним регионам."],["Какие работы можно заказать?","Укладку тротуарной плитки, установку бордюров, асфальтирование, подготовку оснований, благоустройство и зимнее обслуживание."],["Как получить расчёт стоимости?","Опишите задачу и оставьте номер телефона в форме. Форма пока демонстрационная; отправка заявок будет подключена отдельным этапом."],["Можно ли приложить фотографии объекта?","В текущей версии сайта загрузка фотографий ещё не подключена. Возможность прикрепления файлов будет добавлена вместе с безопасной обработкой заявок."]],
  footer:"Строительные и благоустроительные работы в Эстонии."
};
const et = {
  nav:["Teenused","Materjalid","Portfoolio","Tehnika","Ettevõttest","KKK","Kontakt"],
  materials:"Materjalid",materialsTitle:"Materjalide valik vastavalt tööle",materialsText:"Materjalide koosseis ja kogused täpsustatakse konkreetse objekti hinnapakkumise koostamisel. Avalikku hinnakirja praegu ei avalda.",materialsNote:"Kataloog täieneb, kui tootevalik ja tehnilised andmed on kinnitatud.",
  eyebrow:"Ehitus · heakorratööd · Eesti", title:"Hästi tehtud töö loob korrastatud ruumi.",
  intro:"Sillutiskivide paigaldus, äärekivid, asfalteerimine ja territooriumide heakorratööd.",
  cta:"Küsi hinnapakkumist",more:"Vaata teenuseid",services:"Meie teenused",servicesTitle:"Tööd, mis loovad tugeva aluse",
  list:[["01","Sillutiskivid","Katete rajamine hoovidele, kõnniteedele ja avalikele aladele."],["02","Äärekivid","Tee- ja aiapiirete paigaldus koos aluspinna ettevalmistusega."],["03","Asfalteerimine","Asfaltkatete rajamine ja uuendamine."],["04","Aluspinna ettevalmistus","Ettevalmistavad pinnase- ja ehitustööd."],["05","Heakorratööd","Territooriumide terviklik korrastamine."],["06","Talvine hooldus","Hooajaline lumekoristus territooriumidel ja parklates."]],
  aboutVisualLabel:"TUGEV ALUS IGale PROJEKTILE",about:"Praktiline lähenemine. Korralik teostus.",aboutText:"Teostame ehitus- ja heakorratöid Eestis. Pöörame tähelepanu aluspinna ettevalmistusele, paigalduse kvaliteedile ja korrale objektil.",
  region:"Tegutseme üle Eesti",regionText:"Erilist tähelepanu pöörame Ida-Virumaale ja naaberpiirkondadele: Narva, Jõhvi, Sillamäe ja Kohtla-Järve.",
  portfolio:"Meie tööd",portfolioText:"Portfoolio täieneb kontrollitud objektifotodega pärast avaldamisõiguste kinnitamist.",
  equipment:"Töödeks vajalik tehnika",equipmentIntro:"Kasutatav tehnika valitakse töö iseloomu ja objekti tingimuste järgi.",equipmentItems:["Asfaldilaotur","Traktorid","Bobcat","Teerull","Laadurid"],faqEyebrow:"Korduma kippuvad küsimused",contactEyebrow:"Kontakt",contact:"Kirjeldage oma töövajadust",contactText:"Jätke oma telefoninumber — arutame ülesande läbi ja koostame pakkumise.",
  name:"Teie nimi",phone:"Telefon",email:"E-post (valikuline)",message:"Kirjeldage lühidalt tööd",send:"Koosta päring",
  formNote:"Päringuvorm on esialgu näidis. Turvaline päringute saatmine lisatakse järgmises etapis.",
  faqTitle:"Korduma kippuvad küsimused",faq:[["Millistes piirkondades te töötate?","Töötame üle Eesti, pöörates erilist tähelepanu Ida-Virumaale ja naaberpiirkondadele."],["Milliseid töid saab tellida?","Sillutiskivide paigaldust, äärekivitöid, asfalteerimist, aluspinna ettevalmistust, heakorratöid ja talvist hooldust."],["Kuidas hinnapakkumist saada?","Kirjeldage tööd ja jätke vormi oma telefoninumber. Vorm on praegu näidis; päringute saatmine lisatakse eraldi arendusetapis."],["Kas objektist saab fotosid lisada?","Praeguses veebiversioonis fotode üleslaadimine veel ei tööta. Failide lisamine tuleb koos päringute turvalise töötlemisega."]],
  footer:"Ehitus- ja heakorratööd Eestis."
};
const en = {
  nav:["Services","Materials","Portfolio","Equipment","About","FAQ","Contact"],
  materials:"Materials",materialsTitle:"Materials selected for each project",materialsText:"Material types and quantities are confirmed when preparing an estimate for a specific site. We do not publish a public price list at this stage.",materialsNote:"The catalogue will grow as the product range and specifications are confirmed.",
  eyebrow:"Construction · landscaping · Estonia",title:"Well-built spaces. Thoughtful results.",
  intro:"Paving installation, kerbs, asphalt works and site landscaping.",cta:"Request an estimate",more:"Explore services",
  services:"What we do",servicesTitle:"Work that builds a solid foundation",
  list:[["01","Paving","Paving surfaces for courtyards, paths and public spaces."],["02","Kerbs","Road and garden kerb installation with base preparation."],["03","Asphalt works","Installation and renewal of asphalt surfaces."],["04","Base preparation","Preparatory groundworks and construction tasks."],["05","Landscaping","Well-planned improvement of surrounding areas."],["06","Winter maintenance","Seasonal snow clearing for sites and parking areas."]],
  aboutVisualLabel:"BUILT ON A SOLID FOUNDATION",about:"A practical approach. Careful execution.",aboutText:"We carry out construction and landscaping works in Estonia, focusing on proper base preparation, quality installation and an orderly site.",
  region:"Working across Estonia",regionText:"With a particular focus on Ida-Viru County and nearby areas: Narva, Jõhvi, Sillamäe and Kohtla-Järve.",
  portfolio:"Selected work",portfolioText:"The portfolio will feature verified project photos once publication rights have been confirmed.",
  equipment:"Equipment for the job",equipmentIntro:"Equipment is selected according to the type of work and site conditions.",equipmentItems:["Asphalt paver","Tractors","Bobcat","Road roller","Loaders"],faqEyebrow:"Frequently asked questions",contactEyebrow:"Contact",contact:"Tell us what needs to be done",contactText:"Leave your phone number and we will discuss the task and prepare an estimate.",
  name:"Your name",phone:"Phone",email:"Email (optional)",message:"Briefly describe the task",send:"Prepare request",
  formNote:"The form is a preview. Secure request submission will be connected in the next development stage.",
  faqTitle:"Frequently asked questions",faq:[["Which areas do you serve?","We work across Estonia, with particular focus on Ida-Viru County and nearby areas."],["Which services can I request?","Paving, kerb installation, asphalt works, base preparation, landscaping and winter maintenance."],["How can I request an estimate?","Describe the task and leave your phone number in the form. The form is currently a preview; request submission will be connected in a separate development stage."],["Can I attach photos of the site?","Photo uploads are not available in the current website version. File attachments will be added together with secure request processing."]],
  footer:"Construction and landscaping works in Estonia."
};
export const content:Record<Locale,typeof ru> = {ru,et,en};
export function isLocale(value:string):value is Locale{return locales.includes(value as Locale);}
