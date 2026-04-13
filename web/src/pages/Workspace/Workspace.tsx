import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import StepBar from '../../components/StepBar/StepBar';
import SceneCard from '../../components/SceneCard/SceneCard';
import EditDrawer from '../../components/EditDrawer/EditDrawer';
import BrainstormPanel from '../../components/BrainstormPanel/BrainstormPanel';
import Toast from '../../components/Toast/Toast';
import type { Scene } from '../../components/SceneCard/SceneCard';
import styles from './Workspace.module.css';

interface Character {
  id: string;
  name: string;
  description: string;
  reference_images: string[];
}

interface BrainstormSessionSummary {
  status: string;
}

interface Project {
  id: string;
  name: string;
  original_script: string;
  scenes: Scene[];
  characters: Character[];
  brainstorm_session?: BrainstormSessionSummary;
}

interface ToastItem {
  id: number;
  message: string;
  type: 'success' | 'error';
}

let toastIdCounter = 0;

export default function Workspace() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t } = useI18n();

  const [projectName, setProjectName] = useState('');
  const [script, setScript] = useState('');
  const [showScriptEditor, setShowScriptEditor] = useState(false);
  const [editingScript, setEditingScript] = useState('');
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [characters, setCharacters] = useState<Character[]>([]);
  const [brainstormStatus, setBrainstormStatus] = useState<string>('');
  const [currentStep, setCurrentStep] = useState(0);
  const [selectedScene, setSelectedScene] = useState<Scene | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const prevScenesRef = useRef<Scene[]>([]);
  const selectedSceneRef = useRef<Scene | null>(null);
  const initialLoadRef = useRef(true);

  const updateSelectedScene = useCallback((scene: Scene | null) => {
    selectedSceneRef.current = scene;
    setSelectedScene(scene);
  }, []);

  const addToast = useCallback((message: string, type: 'success' | 'error') => {
    const newId = ++toastIdCounter;
    setToasts(prev => [...prev, { id: newId, message, type }]);
  }, []);

  const dismissToast = useCallback((toastId: number) => {
    setToasts(prev => prev.filter(t => t.id !== toastId));
  }, []);

  const detectStatusChanges = useCallback(
    (oldScenes: Scene[], newScenes: Scene[]) => {
      for (const newScene of newScenes) {
        const oldScene = oldScenes.find(s => s.scene_number === newScene.scene_number);
        if (!oldScene) continue;

        for (let step = 1; step <= 5; step++) {
          const key = `step${step}` as keyof Scene;
          const oldStatus = (oldScene[key] as any)?.status;
          const newStatus = (newScene[key] as any)?.status;

          if (oldStatus === newStatus) continue;

          if (newStatus === 'completed' && oldStatus !== 'completed') {
            addToast(
              `Scene #${newScene.scene_number < 10 ? '0' : ''}${newScene.scene_number} - Step ${step} ${t('completed').toLowerCase()}`,
              'success',
            );
          } else if (newStatus === 'failed' && oldStatus !== 'failed') {
            addToast(
              `Scene #${newScene.scene_number < 10 ? '0' : ''}${newScene.scene_number} - Step ${step} ${t('failed').toLowerCase()}`,
              'error',
            );
          }
        }
      }
    },
    [addToast, t],
  );

  const fetchProject = useCallback(
    async (showLoading = false) => {
      try {
        if (showLoading) setLoading(true);
        setError('');
        const data = await api.get<Project>(`/api/projects/${id}`);
        setProjectName(data.name);
        setScript(data.original_script || '');
        setCharacters(data.characters || []);
        setBrainstormStatus(data.brainstorm_session?.status || '');

        const newScenes = data.scenes || [];

        // Detect status transitions (only during polling, not initial load)
        if (prevScenesRef.current.length > 0) {
          detectStatusChanges(prevScenesRef.current, newScenes);
        }
        prevScenesRef.current = newScenes;
        setScenes(newScenes);

        // On initial load, default to step 0 if no scenes, otherwise step 1
        if (initialLoadRef.current) {
          initialLoadRef.current = false;
          if (newScenes.length > 0) {
            setCurrentStep(1);
          } else {
            setCurrentStep(0);
          }
        }

        // Update selectedScene if it's open, so the drawer reflects latest data
        if (selectedSceneRef.current) {
          const updated = newScenes.find(
            s => s.scene_number === selectedSceneRef.current!.scene_number,
          );
          if (updated) updateSelectedScene(updated);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : t('error'));
      } finally {
        if (showLoading) setLoading(false);
      }
    },
    [id, t, detectStatusChanges],
  );

  useEffect(() => {
    fetchProject(true);
  }, [fetchProject]);

  // Polling every 3 seconds
  useEffect(() => {
    intervalRef.current = setInterval(() => {
      fetchProject(false);
    }, 3000);
    return () => {
      if (intervalRef.current) clearInterval(intervalRef.current);
    };
  }, [fetchProject]);

  const handleGenerate = async () => {
    try {
      setGenerating(true);
      setError('');
      await api.post(`/api/projects/${id}/generate/step1`);
      await fetchProject(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setGenerating(false);
    }
  };

  const handleSaveScript = async () => {
    try {
      setError('');
      await api.patch(`/api/projects/${id}`, { original_script: editingScript });
      setScript(editingScript);
      setShowScriptEditor(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const handleSaveScriptAndRegenerate = async () => {
    try {
      setGenerating(true);
      setError('');
      await api.patch(`/api/projects/${id}`, { original_script: editingScript });
      setScript(editingScript);
      setShowScriptEditor(false);
      await api.post(`/api/projects/${id}/generate/step1`);
      await fetchProject(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setGenerating(false);
    }
  };

  const handleDrawerUpdate = () => {
    // Immediately re-fetch instead of waiting for poll
    fetchProject(false);
  };

  const handleStoryboardGenerated = () => {
    // After brainstorm confirms brief and generates storyboard, switch to Step 1
    setCurrentStep(1);
    fetchProject(false);
  };

  const sceneCounts: Record<number, { total: number; completed: number }> = {};
  // Step 0: completed if brainstorm session is completed
  sceneCounts[0] = {
    total: 1,
    completed: brainstormStatus === 'completed' ? 1 : 0,
  };
  for (let step = 1; step <= 5; step++) {
    const key = `step${step}` as keyof Scene;
    const total = scenes.length;
    const completed = scenes.filter(s => {
      const stepData = s[key] as any;
      return stepData?.status === 'completed';
    }).length;
    sceneCounts[step] = { total, completed };
  }

  if (loading) {
    return <div className={styles.center}>{t('loading')}</div>;
  }

  return (
    <div className={styles.page}>
      <div className={styles.toolbar}>
        <button
          className={styles.backBtn}
          onClick={() => navigate(`/project/${id}/characters`)}
        >
          {t('back')}
        </button>
        <span className={styles.projectName}>{projectName}</span>
      </div>

      {error && <div className={styles.error}>{error}</div>}

      <StepBar
        activeStep={currentStep}
        onStepClick={setCurrentStep}
        sceneCounts={sceneCounts}
      />

      {/* Step 0: Brainstorm Panel */}
      {currentStep === 0 && id && (
        <BrainstormPanel
          projectId={id}
          onStoryboardGenerated={handleStoryboardGenerated}
        />
      )}

      {/* Steps 1-5: Card grid + edit drawer */}
      {currentStep >= 1 && (
        <>
          {scenes.length === 0 ? (
            <div className={styles.emptyState}>
              <p className={styles.emptyText}>{t('storyboard')}</p>
              <button
                className={styles.generateBtn}
                onClick={handleGenerate}
                disabled={generating}
              >
                {generating ? t('loading') : t('generate') + ' ' + t('storyboard')}
              </button>
            </div>
          ) : (
            <>
              {/* Step 1: show script editor + regenerate controls */}
              {currentStep === 1 && (
                <div className={styles.scriptSection}>
                  <div className={styles.scriptToolbar}>
                    <button
                      className={styles.editScriptBtn}
                      onClick={() => {
                        setEditingScript(script);
                        setShowScriptEditor(!showScriptEditor);
                      }}
                    >
                      {showScriptEditor ? t('cancel') : t('edit_script')}
                    </button>
                    <button
                      className={styles.regenerateBtn}
                      onClick={handleGenerate}
                      disabled={generating}
                    >
                      {generating ? t('loading') : t('regenerate_storyboard')}
                    </button>
                  </div>
                  {showScriptEditor && (
                    <div className={styles.scriptEditor}>
                      <textarea
                        className={styles.scriptTextarea}
                        value={editingScript}
                        onChange={e => setEditingScript(e.target.value)}
                        rows={6}
                        placeholder={t('script')}
                      />
                      <div className={styles.scriptActions}>
                        <button className={styles.saveBtn} onClick={handleSaveScript}>
                          {t('save')}
                        </button>
                        <button
                          className={styles.generateBtn}
                          onClick={handleSaveScriptAndRegenerate}
                          disabled={generating}
                        >
                          {generating ? t('loading') : t('save') + ' + ' + t('regenerate_storyboard')}
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}

              <div className={styles.grid}>
                {scenes.map(scene => (
                  <SceneCard
                    key={scene.scene_number}
                    scene={scene}
                    currentStep={currentStep}
                    onClick={() => updateSelectedScene(scene)}
                  />
                ))}
              </div>
            </>
          )}
        </>
      )}

      {selectedScene && id && currentStep >= 1 && (
        <EditDrawer
          scene={selectedScene}
          currentStep={currentStep}
          characters={characters}
          projectId={id}
          onClose={() => updateSelectedScene(null)}
          onUpdate={handleDrawerUpdate}
        />
      )}

      {/* Toast stack */}
      {toasts.map((toast, index) => (
        <div
          key={toast.id}
          style={{ transform: `translateY(-${index * 60}px)` }}
        >
          <Toast
            message={toast.message}
            type={toast.type}
            onDismiss={() => dismissToast(toast.id)}
          />
        </div>
      ))}
    </div>
  );
}
