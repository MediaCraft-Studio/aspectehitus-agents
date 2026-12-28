import {NextRequest,NextResponse} from "next/server";

const supportedLocales=new Set(["ru","et","en"]);

export function middleware(request:NextRequest){
  const firstSegment=request.nextUrl.pathname.split("/")[1];
  const locale=supportedLocales.has(firstSegment)?firstSegment:"ru";
  const requestHeaders=new Headers(request.headers);
  requestHeaders.set("x-site-locale",locale);
  return NextResponse.next({request:{headers:requestHeaders}});
}

export const config={
  matcher:["/((?!_next/static|_next/image|favicon.ico|.*\\..*).*)"]
};
