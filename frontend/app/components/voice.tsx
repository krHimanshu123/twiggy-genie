"use client";
import {useEffect,useState} from "react";
import {Mic,Volume2} from "lucide-react";

export default function Voice({setInput,reply}:{setInput:(s:string)=>void;reply:string}){
  const [supported,setSupported]=useState(false);
  const [speech,setSpeech]=useState(false);
  const [status,setStatus]=useState("");
  useEffect(()=>{
    setSupported("SpeechRecognition" in window||"webkitSpeechRecognition" in window);
    setSpeech("speechSynthesis" in window);
    return ()=>window.speechSynthesis?.cancel();
  },[]);
  function listen(){
    const browser=window as any;
    const recognition=new (browser.SpeechRecognition||browser.webkitSpeechRecognition)();
    recognition.lang="en-IN";
    recognition.onresult=(e:any)=>{setInput(e.results[0][0].transcript);setStatus("Review before sending.")};
    recognition.onerror=()=>setStatus("Voice unavailable. Type your request.");
    recognition.onend=()=>setStatus(s=>s==="Listening…"?"Try again or type.":s);
    setStatus("Listening…");recognition.start();
  }
  return <div className="voice-actions">{supported&&<button title="Your browser may send audio to its recognition service" disabled={status==="Listening…"} onClick={listen}><Mic size={15}/> Dictate</button>}
    {speech&&reply&&<button onClick={()=>{speechSynthesis.cancel();speechSynthesis.speak(new SpeechSynthesisUtterance(reply))}}><Volume2 size={15}/> Read reply</button>}
    <span role="status">{status||(!supported?"Voice input unavailable in this browser.":"")}</span></div>;
}
