"use client";
import { useState, type FormEvent } from "react";
import { ArrowRight, LockKeyhole, Mail, ShieldCheck, Sparkles, Target, Users } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const [mode,setMode]=useState<"signin"|"signup">("signin");
  const [email,setEmail]=useState("");
  const [password,setPassword]=useState("");
  const [message,setMessage]=useState("");
  const [loading,setLoading]=useState(false);
  function destination() {
    const next=new URL(window.location.href).searchParams.get("next")||"/";
    return next.startsWith("/")&&!next.startsWith("//")?next:"/";
  }
  async function submit(event:FormEvent<HTMLFormElement>) {
    event.preventDefault();setMessage("");setLoading(true);
    try {
      const supabase=createClient();
      if(mode==="signin") {
        const {error}=await supabase.auth.signInWithPassword({email:email.trim(),password});
        if(error)throw error;
        window.location.assign(destination());return;
      }
      const emailRedirectTo=window.location.origin+"/auth/callback?next="+encodeURIComponent(destination());
      const {data,error}=await supabase.auth.signUp({email:email.trim(),password,options:{emailRedirectTo}});
      if(error)throw error;
      if(data.session){window.location.assign(destination());return;}
      setMessage("Account created. Check your email for the confirmation link, then return here to sign in.");
    } catch(error) {
      setMessage(error instanceof Error?error.message:"Authentication failed. Please try again.");
    } finally {setLoading(false);}
  }
  return <main className="auth-shell">
    <section className="auth-visual">
      <div className="auth-brand"><div className="brand-mark">R</div><div><div className="auth-brand-name">ReachForge</div><div className="auth-brand-caption">THOUGHTFUL OUTREACH</div></div></div>
      <div className="auth-visual-content">
        <div className="auth-kicker"><Sparkles size={14}/> RESEARCH BEFORE REACHING OUT</div>
        <h1>Make every introduction worth opening.</h1>
        <p>Find the right people at the right companies, understand why they matter to your goals, and write a thoughtful first message with evidence behind it.</p>
        <div className="auth-feature-list">
          <div><Target size={17}/> Match recommendations with clear reasoning</div>
          <div><ShieldCheck size={17}/> Your profile and drafts stay private to your account</div>
          <div><Users size={17}/> Explore a curated sample of Indian startups</div>
        </div>
      </div>
      <div className="auth-visual-foot">REACHFORGE · THOUGHTFUL OUTREACH, BUILT ON CONTEXT</div>
    </section>
    <section className="auth-form-side"><div className="auth-card">
      <div className="auth-brand auth-brand-light"><div className="brand-mark">R</div><div><div className="auth-brand-name">ReachForge</div><div className="auth-brand-caption">THOUGHTFUL OUTREACH</div></div></div>
      <h2>{mode==="signin"?"Welcome back":"Create your workspace"}</h2>
      <p className="auth-subtitle">{mode==="signin"?"Sign in to continue to your private outreach workspace.":"Create an account to keep your profile, drafts and activity private."}</p>
      <form onSubmit={submit}>
        <label htmlFor="email">EMAIL ADDRESS</label>
        <div className="auth-input"><Mail size={16}/><input id="email" type="email" autoComplete="email" required value={email} onChange={e=>setEmail(e.target.value)} placeholder="you@example.com"/></div>
        <label htmlFor="password">PASSWORD</label>
        <div className="auth-input"><LockKeyhole size={16}/><input id="password" type="password" autoComplete={mode==="signin"?"current-password":"new-password"} minLength={8} required value={password} onChange={e=>setPassword(e.target.value)} placeholder="At least 8 characters"/></div>
        {message&&<p role="status" className="auth-message">{message}</p>}
        <button type="submit" disabled={loading}>{loading?"Please wait…":mode==="signin"?"Sign in":"Create account"} <ArrowRight size={15}/></button>
      </form>
      <div className="auth-switch">{mode==="signin"?"New to ReachForge?":"Already have an account?"}<button onClick={()=>{setMode(mode==="signin"?"signup":"signin");setMessage("");}}>{mode==="signin"?"Create account":"Sign in"}</button></div>
      <p className="auth-footnote">Your candidate profile, saved drafts and outreach history are stored separately for each account. Startup and founder research records are shared read-only.</p>
    </div></section>
  </main>;
}
