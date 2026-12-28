import {headers} from "next/headers";
import type {Metadata} from "next";
import "./globals.css";

export const metadata:Metadata={
  title:"Aspectehitus OÜ — ehitus- ja heakorratööd Eestis",
  description:"Sillutiskivide paigaldus, äärekivid, asfalteerimine ja heakorratööd Eestis."
};

export default async function RootLayout({children}:{children:React.ReactNode}){
  const requestHeaders=await headers();
  const locale=requestHeaders.get("x-site-locale");
  const lang=locale==="et"||locale==="en"?locale:"ru";
  return <html lang={lang}><body>{children}</body></html>;
}
