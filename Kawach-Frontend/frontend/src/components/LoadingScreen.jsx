import React, { useEffect, useState } from 'react';
import { Shield, Activity } from 'lucide-react';

export const LoadingScreen = ({ onComplete }) => {
  const [progress, setProgress] = useState(0);
  const [loadingText, setLoadingText] = useState('Initializing...');

  useEffect(() => {
    const loadingSteps = [
      { progress: 20, text: 'Loading security modules...' },
      { progress: 40, text: 'Connecting to threat intelligence...' },
      { progress: 60, text: 'Initializing ML models...' },
      { progress: 80, text: 'Establishing secure connection...' },
      { progress: 100, text: 'Ready' }
    ];

    let currentStep = 0;
    const interval = setInterval(() => {
      if (currentStep < loadingSteps.length) {
        setProgress(loadingSteps[currentStep].progress);
        setLoadingText(loadingSteps[currentStep].text);
        currentStep++;
      } else {
        clearInterval(interval);
        setTimeout(() => {
          if (onComplete) onComplete();
        }, 500);
      }
    }, 600);

    return () => clearInterval(interval);
  }, [onComplete]);

  return (
    <div className="fixed inset-0 bg-gradient-to-br from-background via-card to-background flex items-center justify-center z-50">
      <div className="text-center space-y-8 px-8">
        {/* Logo */}
        <div className="relative inline-block">
          <div className="absolute inset-0 animate-ping opacity-20">
            <Shield className="w-32 h-32 text-primary" strokeWidth={1.5} />
          </div>
          <div className="relative">
            <Shield className="w-32 h-32 text-primary" strokeWidth={2} />
            <Activity 
              className="w-12 h-12 text-primary absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2" 
              strokeWidth={2.5}
            />
          </div>
        </div>

        {/* Brand Name */}
        <div>
          <h1 className="text-5xl font-bold tracking-wider text-foreground mb-2">
            KAWACH
          </h1>
          <p className="text-sm text-muted-foreground tracking-widest uppercase">
            AI-Driven Network Defense
          </p>
        </div>

        {/* Progress Bar */}
        <div className="w-80 max-w-full mx-auto space-y-3">
          <div className="h-1 bg-muted rounded-full overflow-hidden">
            <div 
              className="h-full bg-primary transition-all duration-500 ease-out"
              style={{ width: `${progress}%` }}
            />
          </div>
          <p className="text-xs text-muted-foreground font-mono">
            {loadingText}
          </p>
        </div>

        {/* Tagline */}
        <div className="pt-8">
          <p className="text-xs text-muted-foreground">
            Shielding Naval Cyberspace
          </p>
        </div>
      </div>

      {/* Animated grid background */}
      <div className="absolute inset-0 opacity-5 pointer-events-none">
        <div 
          className="absolute inset-0"
          style={{
            backgroundImage: `
              linear-gradient(hsl(var(--primary)) 1px, transparent 1px),
              linear-gradient(90deg, hsl(var(--primary)) 1px, transparent 1px)
            `,
            backgroundSize: '50px 50px'
          }}
        />
      </div>
    </div>
  );
};