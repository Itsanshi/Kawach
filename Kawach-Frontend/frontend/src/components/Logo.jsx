import React from 'react';
import { Shield, Activity } from 'lucide-react';

export const Logo = ({ variant = 'full', className = '' }) => {
  if (variant === 'icon') {
    return (
      <div className={`relative ${className}`}>
        <Shield className="w-8 h-8 text-primary" strokeWidth={2} />
        <Activity className="w-4 h-4 text-primary absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" strokeWidth={2.5} />
      </div>
    );
  }

  return (
    <div className={`flex items-center gap-3 ${className}`}>
      <div className="relative">
        <Shield className="w-8 h-8 text-primary" strokeWidth={2} />
        <Activity className="w-4 h-4 text-primary absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" strokeWidth={2.5} />
      </div>
      <div className="flex flex-col">
        <span className="text-xl font-bold tracking-wide text-foreground">KAWACH</span>
        <span className="text-[10px] text-muted-foreground tracking-wider uppercase">Network Defense</span>
      </div>
    </div>
  );
};