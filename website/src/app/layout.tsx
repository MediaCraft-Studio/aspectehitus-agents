import type { Metadata } from "next";
import "./globals.css";
import LocaleDocumentSettings from "./locale-document-settings";
export const metadata:Metadata={title:"Aspectehitus OÜ — ehitus- ja heakorratööd Eestis",description:"Sillutiskivide paigaldus, äärekivid, asfalteerimine ja heakorratööd Eestis."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="ru"><body><LocaleDocumentSettings/>{children}</body></html>}
