"use client";
import {useState} from "react";
import WorkspaceNav from "../components/workspace-nav";
import {AnyObject,getSessionToken,api} from "../components/api";
export default function TrustLab(){
  const [checks,setChecks]=useState<AnyObject[]>([]);
  const [status,setStatus]=useState("Run a fresh set of isolated checks. Your own cart stays unchanged.");
  async function run(){
    setChecks([]);setStatus("Running…");
    try{
      const response=await api("/api/trust",await getSessionToken(),{method:"POST"});
      setChecks(response.checks);setStatus(response.checks.filter((x:AnyObject)=>x.passed).length+" of "+response.checks.length+" passed");
    }catch(e:any){setStatus("Unavailable · "+e.message)}
  }
  return <main className="workspace-page"><div className="app-shell"><WorkspaceNav active="trust"/><section className="app-main lab"><h1>Trust Lab</h1><p role="status">{status}</p><button className="button button-dark" disabled={status==="Running…"} onClick={run}>Run checks</button>{checks.map(t=><details key={t.label}><summary>{t.label} · {t.passed?"Passed":"Failed"}</summary><p>Expected {t.expected} · observed {t.actual}</p></details>)}</section><aside className="app-right"><h2>How this works</h2><p>Each run uses a temporary account inside a transaction that rolls back. These checks exercise commerce rules independently of Gemini.</p></aside></div></main>
}
