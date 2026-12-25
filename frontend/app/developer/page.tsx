"use client";
import {useEffect,useState} from "react";
import WorkspaceNav from "../components/workspace-nav";
import {AnyObject,getSessionToken,mcp} from "../components/api";

export default function Observatory(){
  const [tools,setTools]=useState<AnyObject[]>([]);
  const [trace,setTrace]=useState<AnyObject[]>([]);
  const [status,setStatus]=useState("Checking MCP…");
  async function inspect(){
    try{
      const token=await getSessionToken();
      const init=await mcp(token,"initialize",{protocolVersion:"2025-11-25",capabilities:{},clientInfo:{name:"Observatory",version:"1"}});
      const list=await mcp(token,"tools/list");
      const call=await mcp(token,"tools/call",{name:"view_cart",arguments:{}});
      setTools(list.result.tools);
      setTrace([{name:"initialize",ms:init.ms,ok:true},{name:"tools/list",ms:list.ms,ok:true},{name:"view_cart",ms:call.ms,ok:true},...JSON.parse(sessionStorage.getItem("twiggy_trace")||"[]")]);
      setStatus("Authenticated · "+init.result.protocolVersion+" · "+list.result.tools.length+" tools");
    }catch(e:any){setStatus("Unavailable · "+e.message);setTools([]);setTrace([])}
  }
  useEffect(()=>{inspect()},[]);
  return <main className="workspace-page"><div className="app-shell"><WorkspaceNav active="developer"/><section className="app-main lab"><h1>MCP Observatory</h1><p>{status}</p><button className="button button-dark" onClick={inspect}>Check connection</button>
  {tools.map(t=><details key={t.name}><summary>{t.name}</summary><p>{t.description}</p><pre>{JSON.stringify({input:t.inputSchema,output:t.outputSchema},null,2)}</pre></details>)}</section>
  <aside className="app-right"><h2>Protocol trace</h2><p>Connection checks and last chat in this tab</p>{trace.map((t,i)=><p key={i}>{t.name} · {t.ok?"OK":"error"} · {t.ms} ms</p>)}</aside></div></main>
}
