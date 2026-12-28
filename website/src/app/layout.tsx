import type { Metadata } from "next";
import "./globals.css";
export const metadata:Metadata={title:"Aspectehitus OÜ — ehitus- ja heakorratööd Eestis",description:"Sillutiskivide paigaldus, äärekivid, asfalteerimine ja heakorratööd Eestis."};
export default function RootLayout({children}:{children:React.ReactNode}){return <html lang="ru"><body>{children}</body></html>}
