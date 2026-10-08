'use client';

import React from 'react';
import { X, MapPin, Phone, Clock, Languages, Award, AlertCircle, CalendarCheck } from 'lucide-react';
import { Provider } from '@/types/provider';
import { useLanguage } from '@/locales/LanguageContext';

interface ProviderModalProps {
  isOpen: boolean;
  onClose: () => void;
  provider: Provider | null;
}

export const ProviderModal: React.FC<ProviderModalProps> = ({
  isOpen,
  onClose,
  provider,
}) => {
  const { t } = useLanguage();

  if (!isOpen || !provider) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 select-none">
      {/* Backdrop */}
      <div
        onClick={onClose}
        className="fixed inset-0 bg-slate-900/60 backdrop-blur-sm transition-opacity"
      ></div>

      {/* Modal Dialog */}
      <div className="bg-white rounded-3xl shadow-2xl border border-slate-200 w-full max-w-lg relative z-10 overflow-hidden animate-in zoom-in-95 duration-200">
        {/* Header */}
        <div className="p-6 bg-gradient-to-r from-slate-900 to-slate-800 text-white flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-cyan-500/20 text-cyan-400 flex items-center justify-center border border-cyan-400/30">
              <MapPin className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base text-white tracking-tight">
                {t.providerMatching}
              </h3>
              <p className="text-xs text-slate-400 font-medium">
                Synthetic healthcare provider locator
              </p>
            </div>
          </div>

          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-700 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        <div className="p-6 space-y-5">
          {/* Provider Card Header */}
          <div className="flex items-start justify-between gap-4">
            <div>
              <h4 className="text-lg font-extrabold text-slate-900">
                {provider.name}
              </h4>
              <p className="text-xs font-semibold text-cyan-700 mt-0.5">
                {provider.specialty}
              </p>
              <p className="text-xs text-slate-500 mt-0.5">{provider.facility}</p>
            </div>

            <div className="bg-emerald-50 border border-emerald-200 text-emerald-800 px-3 py-1.5 rounded-2xl text-center shrink-0">
              <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-600">
                Compatibility
              </div>
              <div className="text-base font-black text-emerald-700">
                {provider.compatibility}%
              </div>
            </div>
          </div>

          {/* Details */}
          <div className="space-y-3 bg-slate-50 p-4 rounded-2xl border border-slate-100 text-xs">
            <div className="flex items-start gap-2.5 text-slate-700">
              <MapPin className="w-4 h-4 text-slate-400 shrink-0 mt-0.5" />
              <span>{provider.location}</span>
            </div>

            {provider.phone && (
              <div className="flex items-center gap-2.5 text-slate-700">
                <Phone className="w-4 h-4 text-slate-400 shrink-0" />
                <span className="font-mono">{provider.phone}</span>
              </div>
            )}

            {provider.availability && (
              <div className="flex items-center gap-2.5 text-slate-700">
                <Clock className="w-4 h-4 text-slate-400 shrink-0" />
                <span>{provider.availability}</span>
              </div>
            )}

            <div className="flex items-center gap-2.5 text-slate-700 pt-1 border-t border-slate-200/60">
              <Languages className="w-4 h-4 text-slate-400 shrink-0" />
              <div className="flex items-center gap-1.5 flex-wrap">
                {provider.languages.map((lang, idx) => (
                  <span
                    key={idx}
                    className="bg-white border border-slate-200 text-slate-700 text-[10px] font-bold px-2 py-0.5 rounded-md"
                  >
                    {lang}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Informational Disclaimer Notice */}
          <div className="bg-amber-50 border border-amber-200/80 rounded-2xl p-4 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
            <p className="text-xs text-amber-900 font-medium leading-relaxed">
              {provider.disclaimer}
            </p>
          </div>
        </div>

        {/* Footer */}
        <div className="p-4 bg-slate-50 border-t border-slate-200 flex items-center justify-between">
          <button
            onClick={onClose}
            className="w-full bg-slate-900 hover:bg-slate-800 text-white font-bold text-xs py-3 rounded-xl transition-colors"
          >
            {t.close}
          </button>
        </div>
      </div>
    </div>
  );
};
