export const API = "/commerce";
export type AnyObject = Record<string, any>;
export interface Reply {
  message: string; tool_calls: string[]; results?: AnyObject[]; provider: string;
  additional?: boolean; trace?: AnyObject[]; provider_error?: string; preview?: AnyObject; order?: AnyObject; context: AnyObject; safety: AnyObject;
}

export class SessionExpired extends Error {
  constructor() { super("Session expired. Sign in again or sign out for a new demo."); }
}

export function saveAccountToken(token: string) {
  localStorage.setItem("twiggy_account", "1");
  localStorage.setItem("twiggy_token", token);
}

export async function api<T = AnyObject>(path: string, token: string, init: RequestInit = {}): Promise<T> {
  let response: Response;
  try {
    response = await fetch(API + path, { cache:"no-store", signal:AbortSignal.timeout(35000), ...init,
      headers: {"Content-Type":"application/json", ...(token ? {Authorization:"Bearer "+token} : {}), ...init.headers} });
  } catch (e) {
    throw new Error(e instanceof Error && e.name==="TimeoutError" ? "Request timed out. Check your cart and orders before trying again." : "Cannot reach the food service. Check your connection and refresh.");
  }
  const body = await response.json().catch(()=>null);
  if (!response.ok) {
    if (response.status === 401 && token) throw new SessionExpired();
    if (response.status === 429) throw new Error("Too many requests. Please wait before trying again.");
    if (response.status >= 500) throw new Error(body?.detail?.message || "Service unavailable. Refresh to check the latest state.");
    throw new Error(body?.detail?.message || body?.detail?.[0]?.msg || body?.error?.message || "Check your input ("+response.status+")");
  }
  if (!body || typeof body !== "object") throw new Error("Invalid service response. Please refresh.");
  return body;
}

let opening: Promise<string> | undefined;
export async function getSessionToken(): Promise<string> {
  const saved = localStorage.getItem("twiggy_token");
  if (saved) return saved;
  return opening ??= api<{token:string}>("/api/eval/token", "", { method:"POST", body:JSON.stringify({ diet:"veg", allergens:[], city:"Bengaluru", budget:500 }) })
    .then(({token}) => {
      if (!token) throw new Error("Session could not be started.");
      const current = localStorage.getItem("twiggy_token");
      if (current) return current;
      localStorage.removeItem("twiggy_account");
      sessionStorage.removeItem("twiggy_trace");
      localStorage.setItem("twiggy_token", token);
      return token;
    })
    .finally(()=>{opening=undefined});
}

export async function chatStream(token:string,text:string,confirmation_id:string|undefined,progress:(tool:string)=>void):Promise<Reply>{
  const r=await fetch(API+"/api/chat/stream",{method:"POST",signal:AbortSignal.timeout(38000),headers:{"Content-Type":"application/json",Authorization:"Bearer "+token},body:JSON.stringify({text,confirmation_id})})
    .catch(()=>{throw new Error("Connection lost or timed out. Refresh the cart and order history before trying again.")});
  if(!r.ok || !r.body) throw new Error(r.status===401?"Session expired. Sign in again.":r.status===429?"Too many requests. Wait and retry.":"Chat unavailable. Refresh to check the backend.");
  const reader=r.body.pipeThrough(new TextDecoderStream()).getReader();
  let pending="";
  while(true){
    const {value,done}=await reader.read();
    if(done)break;
    pending+=value;
    const lines=pending.split("\n"); pending=lines.pop()!;
    for(const line of lines){
      if(!line)continue;
      const event=JSON.parse(line);
      if(event.error)throw new Error(event.error);
      if(event.tool)progress(event.tool);
      if(event.reply?.message)return event.reply;
    }
  }
  throw new Error("Incomplete reply. Check your cart and orders before retrying.");
}

export async function mcp(token:string,method:string,params:AnyObject={}){
  const start=performance.now();
  const packet=await api("/mcp",token,{method:"POST",headers:{Accept:"application/json, text/event-stream"},body:JSON.stringify({jsonrpc:"2.0",id:1,method,params})});
  if(packet.error || !packet.result || packet.result.isError)throw new Error("MCP request rejected");
  return {result:packet.result,ms:Math.round(performance.now()-start)};
}
