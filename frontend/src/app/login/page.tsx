"use client";
import { useState, type FormEvent } from "react";
import { ArrowRight, LockKeyhole, Mail } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);
  function destination() {
    const next = new URL(window.location.href).searchParams.get("next") || "/";
    return next.startsWith("/") && !next.startsWith("//") ? next : "/";
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setMessage(""); setLoading(true);
    try {
      const supabase = createClient();
      if (mode === "signin") {
        const { error } = await supabase.auth.signInWithPassword({ email: email.trim(), password });
        if (error) throw error;
        window.location.assign(destination()); return;
      }
      const emailRedirectTo = window.location.origin + "/auth/callback?next=" + encodeURIComponent(destination());
      const { data, error } = await supabase.auth.signUp({ email: email.trim(), password, options: { emailRedirectTo } });
      if (error) throw error;
      if (data.session) { window.location.assign(destination()); return; }
      setMessage("Account created. Check your email for the confirmation link, then return here to sign in.");
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Authentication failed. Please try again.");
    } finally { setLoading(false); }
  }
  return (
    <main className="min-h-screen grid place-items-center bg-slate-50 p-5">
      <section className="panel w-full max-w-md p-7 md:p-9">
        <div className="flex items-center gap-3 mb-8">
          <div className="w-10 h-10 rounded-xl bg-indigo-600 text-white grid place-items-center font-black text-lg">R</div>
          <div><div className="font-extrabold tracking-tight text-lg">ReachForge</div><div className="text-[10px] text-muted tracking-widest">THOUGHTFUL OUTREACH</div></div>
        </div>
        <h1 className="text-2xl font-bold">{mode === "signin" ? "Welcome back" : "Create your account"}</h1>
        <p className="text-sm text-muted mt-2 mb-6">{mode === "signin" ? "Sign in to access your private workspace." : "Create an account to keep your profile, drafts and activity private to you."}</p>
        <form onSubmit={submit} className="space-y-4">
          <div><label htmlFor="email" className="text-xs font-bold text-gray-600">Email address</label><div className="relative mt-2"><Mail size={16} className="absolute left-3 top-3.5 text-gray-400"/><input id="email" className="field pl-9" type="email" autoComplete="email" required value={email} onChange={event => setEmail(event.target.value)} placeholder="you@example.com"/></div></div>
          <div><label htmlFor="password" className="text-xs font-bold text-gray-600">Password</label><div className="relative mt-2"><LockKeyhole size={16} className="absolute left-3 top-3.5 text-gray-400"/><input id="password" className="field pl-9" type="password" autoComplete={mode === "signin" ? "current-password" : "new-password"} minLength={8} required value={password} onChange={event => setPassword(event.target.value)} placeholder="At least 8 characters"/></div></div>
          {message && <p role="status" className="rounded-lg bg-indigo-50 text-indigo-800 border border-indigo-100 p-3 text-sm">{message}</p>}
          <button type="submit" disabled={loading} className="btn btn-primary w-full justify-center flex items-center gap-2">{loading ? "Please wait..." : mode === "signin" ? "Sign in" : "Create account"} <ArrowRight size={15}/></button>
        </form>
        <div className="border-t border-line mt-6 pt-5 text-sm text-center text-muted">{mode === "signin" ? "New to ReachForge?" : "Already have an account?"}<button className="ml-2 text-indigo-700 font-bold" onClick={() => {setMode(mode === "signin" ? "signup" : "signin");setMessage("");}}>{mode === "signin" ? "Create account" : "Sign in"}</button></div>
        <p className="text-[11px] text-muted leading-relaxed mt-6">Your candidate profile, saved drafts and outreach history are stored separately for each account. Startup and founder research records are shared and read-only.</p>
      </section>
    </main>
  );
}
