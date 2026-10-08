'use client';

import React, { useState } from 'react';
import { X, Bot, Send, ShieldAlert, Sparkles } from 'lucide-react';
import { useLanguage } from '@/locales/LanguageContext';

interface AssistantModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const AssistantModal: React.FC<AssistantModalProps> = ({ isOpen, onClose }) => {
  const { t } = useLanguage();
  const [messages, setMessages] = useState([
    {
      sender: 'bot',
      text: 'Hello Rajesh! I am your CarePlan Assistant. I can help explain your discharge instructions, appointment dates, and wound-care steps extracted from your summary.',
      time: '14:52',
    },
    {
      sender: 'bot',
      text: 'Please note: Your CarePlan Assistant will be connected to the backend agent in the full release. I cannot diagnose, modify medications, or provide emergency triage.',
      time: '14:52',
      isNotice: true,
    },
  ]);

  const [input, setInput] = useState('');

  if (!isOpen) return null;

  const handleSend = (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMsg = { sender: 'user', text: input, time: '14:53' };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');

    setTimeout(() => {
      const botResponse = {
        sender: 'bot',
        text: `Your CarePlan Assistant will be connected to the backend FastAPI agent. In the future, I will retrieve exact evidence for: "${input}"`,
        time: '14:53',
        isNotice: true,
      };
      setMessages((prev) => [...prev, botResponse]);
    }, 600);
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 select-none">
      {/* Backdrop */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
      ></div>

      {/* Chat Modal Panel */}
      <div className="bg-white rounded-3xl shadow-2xl border border-slate-200 w-full max-w-lg h-[550px] flex flex-col relative z-10 overflow-hidden animate-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="p-5 bg-gradient-to-r from-[#0b192c] via-[#0f2942] to-[#13375b] text-white flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-400 text-slate-950 flex items-center justify-center font-bold shadow-md shadow-cyan-400/30">
              <Bot className="w-6 h-6" />
            </div>
            <div>
              <h3 className="font-bold text-base text-white tracking-tight flex items-center gap-1.5">
                <span>CarePlan Assistant</span>
                <Sparkles className="w-4 h-4 text-cyan-300" />
              </h3>
              <p className="text-xs text-slate-300 font-medium">
                Grounded Discharge QA Assistant (Synthetic)
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-300 hover:text-white hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Message History */}
        <div className="p-4 flex-1 overflow-y-auto space-y-3 bg-slate-50">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${
                msg.sender === 'user' ? 'items-end' : 'items-start'
              }`}
            >
              <div
                className={`max-w-[85%] rounded-2xl p-3.5 text-xs leading-relaxed ${
                  msg.sender === 'user'
                    ? 'bg-cyan-600 text-white rounded-br-none shadow-sm'
                    : msg.isNotice
                    ? 'bg-amber-50 border border-amber-200 text-amber-900 rounded-bl-none font-medium'
                    : 'bg-white border border-slate-200 text-slate-800 rounded-bl-none shadow-sm'
                }`}
              >
                {msg.isNotice && (
                  <div className="flex items-center gap-1.5 text-amber-700 font-bold mb-1">
                    <ShieldAlert className="w-4 h-4 shrink-0" />
                    <span>Backend Agent Placeholder</span>
                  </div>
                )}
                {msg.text}
              </div>
              <span className="text-[10px] text-slate-400 font-mono mt-1 px-1">
                {msg.time}
              </span>
            </div>
          ))}
        </div>

        {/* Chat Input Bar */}
        <form onSubmit={handleSend} className="p-3 bg-white border-t border-slate-200 flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about medications, appointments, or wound care..."
            className="flex-1 bg-slate-100 border border-slate-200 rounded-xl px-4 py-2.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-cyan-500 font-medium"
          />
          <button
            type="submit"
            className="bg-cyan-500 hover:bg-cyan-600 text-slate-950 font-bold px-4 py-2.5 rounded-xl text-xs transition-colors flex items-center justify-center shrink-0"
          >
            <Send className="w-4 h-4" />
          </button>
        </form>
      </div>
    </div>
  );
};
