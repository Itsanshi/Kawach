import React from 'react';
import { Card } from './ui/card';
import { cn } from '@/lib/utils';
import { TrendingUp, TrendingDown, Minus } from 'lucide-react';

export const MetricCard = ({ 
  title, 
  value, 
  unit = '', 
  trend, 
  trendValue,
  icon: Icon,
  variant = 'default',
  className 
}) => {
  const variantStyles = {
    default: 'border-border',
    success: 'border-success/30 bg-success/5',
    warning: 'border-warning/30 bg-warning/5',
    destructive: 'border-destructive/30 bg-destructive/5',
    primary: 'border-primary/30 bg-primary/5'
  };

  const getTrendIcon = () => {
    if (trend === 'up') return <TrendingUp className="h-4 w-4" />;
    if (trend === 'down') return <TrendingDown className="h-4 w-4" />;
    return <Minus className="h-4 w-4" />;
  };

  const getTrendColor = () => {
    if (trend === 'up') return 'text-success';
    if (trend === 'down') return 'text-destructive';
    return 'text-muted-foreground';
  };

  return (
    <Card 
      className={cn(
        'metric-card p-6 border-2',
        variantStyles[variant],
        className
      )}
    >
      <div className="flex items-start justify-between">
        <div className="flex-1">
          <p className="text-sm text-muted-foreground uppercase tracking-wider mb-2">
            {title}
          </p>
          <div className="flex items-baseline gap-2">
            <h3 className="text-3xl font-bold tracking-tight">
              {value}
            </h3>
            {unit && (
              <span className="text-lg text-muted-foreground font-medium">
                {unit}
              </span>
            )}
          </div>
          {trendValue && (
            <div className={cn('flex items-center gap-1 mt-2 text-sm font-medium', getTrendColor())}>
              {getTrendIcon()}
              <span>{trendValue}</span>
            </div>
          )}
        </div>
        {Icon && (
          <div className={cn(
            'p-3 rounded-lg',
            variant === 'success' && 'bg-success/10 text-success',
            variant === 'warning' && 'bg-warning/10 text-warning',
            variant === 'destructive' && 'bg-destructive/10 text-destructive',
            variant === 'primary' && 'bg-primary/10 text-primary',
            variant === 'default' && 'bg-muted text-muted-foreground'
          )}>
            <Icon className="h-6 w-6" />
          </div>
        )}
      </div>
    </Card>
  );
};