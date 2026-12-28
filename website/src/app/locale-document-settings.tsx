"use client";

import {useEffect} from "react";
import {usePathname} from "next/navigation";

export default function LocaleDocumentSettings(){
  const pathname=usePathname();
  useEffect(()=>{
    const locale=pathname.split("/")[1];
    document.documentElement.lang=["ru","et","en"].includes(locale)?locale:"ru";
  },[pathname]);
  return null;
}
