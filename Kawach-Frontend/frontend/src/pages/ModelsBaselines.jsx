import React, { useState, useEffect } from 'react';
import { Card } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Button } from '../components/ui/button';
import { 
  Brain, 
  Database,
  TrendingUp,
  RefreshCw,
  Download,
  Loader2,
  AlertCircle
} from 'lucide-react';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:3002';

export const ModelsBaselines = () => {
  const [models, setModels] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const fetchModels = async () => {
      try {
        setLoading(true);
        
        // Fetch available models
        const modelsResponse = await fetch(`${API_BASE_URL}/models/available`);
        if (!modelsResponse.ok) {
          throw new Error('Failed to fetch available models');
        }
        
        const modelsData = await modelsResponse.json();
        const modelNames = modelsData.models || [];
        
        // Fetch details for each model
        const modelDetailsPromises = modelNames.map(async (modelName) => {
          try {
            const detailResponse = await fetch(`${API_BASE_URL}/models/${modelName}/info`);
            if (!detailResponse.ok) {
              throw new Error(`Failed to fetch details for ${modelName}`);
            }
            return await detailResponse.json();
          } catch (err) {
            console.error(`Error fetching details for ${modelName}:`, err);
            return null;
          }
        });
        
        const modelDetails = await Promise.all(modelDetailsPromises);
        setModels(modelDetails.filter(m => m !== null));
        setError(null);
      } catch (err) {
        console.error('Error fetching models:', err);
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    
    fetchModels();
  }, []);
  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">ML Models & Baselines</h1>
          <p className="text-muted-foreground mt-1">
            Machine learning model performance and configuration details
          </p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">
            <RefreshCw className="h-4 w-4 mr-2" />
            Retrain Model
          </Button>
          <Button>
            <Download className="h-4 w-4 mr-2" />
            Export Model
          </Button>
        </div>
      </div>

      {/* Loading State */}
      {loading && (
        <Card className="p-12">
          <div className="flex items-center justify-center gap-3">
            <Loader2 className="h-6 w-6 animate-spin text-primary" />
            <p className="text-muted-foreground">Loading models...</p>
          </div>
        </Card>
      )}

      {/* Error State */}
      {error && !loading && (
        <Card className="p-6 border-destructive/30 bg-destructive/5">
          <div className="flex items-center gap-3">
            <AlertCircle className="h-5 w-5 text-destructive" />
            <div>
              <p className="font-semibold text-destructive">Failed to Load Models</p>
              <p className="text-sm text-muted-foreground">{error}</p>
            </div>
          </div>
        </Card>
      )}

      {/* Models List */}
      {!loading && models.length === 0 && !error && (
        <Card className="p-12">
          <div className="text-center">
            <Brain className="h-12 w-12 mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground">No models available</p>
          </div>
        </Card>
      )}

      {!loading && models.length > 0 && (
        <>
          {/* Overall Stats */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <Card className="p-4 border-2 border-green-500/30 bg-green-500/5">
              <div className="text-sm text-muted-foreground mb-1">Total Models</div>
              <div className="text-2xl font-bold">{models.length}</div>
            </Card>
            <Card className="p-4 border-2 border-primary/30 bg-primary/5">
              <div className="text-sm text-muted-foreground mb-1">Avg Accuracy</div>
              <div className="text-2xl font-bold">
                {(models.reduce((sum, m) => sum + (m.accuracy || 0), 0) / models.length * 100).toFixed(2)}%
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-sm text-muted-foreground mb-1">Avg Features</div>
              <div className="text-2xl font-bold">
                {Math.round(models.reduce((sum, m) => sum + (m.num_features || 0), 0) / models.length)}
              </div>
            </Card>
            <Card className="p-4">
              <div className="text-sm text-muted-foreground mb-1">Total Classes</div>
              <div className="text-2xl font-bold">
                {new Set(models.flatMap(m => m.classes || [])).size}
              </div>
            </Card>
          </div>

          {/* Models Details */}
          <div className="space-y-6">
            {models.map((model, index) => (
              <div key={index} className="space-y-4">
                {/* Model Header */}
                <div className="flex items-center justify-between">
                  <h2 className="text-2xl font-bold capitalize">{model.name?.replace(/_/g, ' ') || `Model ${index + 1}`}</h2>
                  <Badge variant="default">{model.type || 'structured_artifact'}</Badge>
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  {/* Model Configuration */}
                  <Card className="p-6">
                    <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                      <Database className="h-5 w-5 text-primary" />
                      Model Configuration
                    </h3>
                    <div className="space-y-3 text-sm">
                      <div className="flex justify-between py-2 border-b border-border">
                        <span className="text-muted-foreground">Model Name</span>
                        <span className="font-mono font-medium">{model.name || 'N/A'}</span>
                      </div>
                      <div className="flex justify-between py-2 border-b border-border">
                        <span className="text-muted-foreground">Type</span>
                        <span className="font-mono font-medium">{model.type || 'N/A'}</span>
                      </div>
                      <div className="flex justify-between py-2 border-b border-border">
                        <span className="text-muted-foreground">Number of Features</span>
                        <span className="font-mono font-medium">{model.num_features || 0}</span>
                      </div>
                      <div className="flex justify-between py-2 border-b border-border">
                        <span className="text-muted-foreground">Encoders</span>
                        <span className="font-mono font-medium">{model.num_encoders || 0}</span>
                      </div>
                      <div className="flex justify-between py-2 border-b border-border">
                        <span className="text-muted-foreground">Classes</span>
                        <span className="font-mono font-medium">{model.classes?.length || 0}</span>
                      </div>
                      <div className="flex justify-between py-2">
                        <span className="text-muted-foreground">Loaded At</span>
                        <span className="font-mono font-medium text-xs">
                          {model.loaded_at ? new Date(model.loaded_at).toLocaleDateString() : 'N/A'}
                        </span>
                      </div>
                      {model.classes && model.classes.length > 0 && (
                        <div className="pt-2">
                          <p className="text-muted-foreground mb-2">Classification Classes:</p>
                          <div className="flex flex-wrap gap-2">
                            {model.classes.map((cls, i) => (
                              <Badge key={i} variant="outline">{cls}</Badge>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  </Card>

                  {/* Performance Metrics */}
                  <Card className="p-6">
                    <h3 className="text-lg font-semibold mb-4">Performance Metrics</h3>
                    <div className="space-y-4">
                      <div>
                        <div className="flex justify-between text-sm mb-2">
                          <span className="text-muted-foreground">Accuracy</span>
                          <span className="font-mono font-medium">
                            {((model.accuracy || 0) * 100).toFixed(2)}%
                          </span>
                        </div>
                        <div className="h-3 bg-muted rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-green-500 transition-all duration-500" 
                            style={{ width: `${(model.accuracy || 0) * 100}%` }} 
                          />
                        </div>
                      </div>
                      <div>
                        <div className="flex justify-between text-sm mb-2">
                          <span className="text-muted-foreground">Precision</span>
                          <span className="font-mono font-medium">
                            {((model.precision || 0) * 100).toFixed(2)}%
                          </span>
                        </div>
                        <div className="h-3 bg-muted rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-primary transition-all duration-500" 
                            style={{ width: `${(model.precision || 0) * 100}%` }} 
                          />
                        </div>
                      </div>
                      <div>
                        <div className="flex justify-between text-sm mb-2">
                          <span className="text-muted-foreground">Recall</span>
                          <span className="font-mono font-medium">
                            {((model.recall || 0) * 100).toFixed(2)}%
                          </span>
                        </div>
                        <div className="h-3 bg-muted rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-blue-500 transition-all duration-500" 
                            style={{ width: `${(model.recall || 0) * 100}%` }} 
                          />
                        </div>
                      </div>
                    </div>
                  </Card>
                </div>

                {/* Features List */}
                {model.features && model.features.length > 0 && (
                  <Card className="p-6">
                    <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                      <Brain className="h-5 w-5 text-primary" />
                      Input Features ({model.features.length})
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
                      {model.features.map((feature, i) => (
                        <Badge key={i} variant="secondary" className="justify-start">
                          <span className="truncate">{feature}</span>
                        </Badge>
                      ))}
                    </div>
                  </Card>
                )}
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};