import { useState, useEffect, useRef, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import StepBar from '../../components/StepBar/StepBar';
import SceneCard from '../../components/SceneCard/SceneCard';
import type { Scene } from '../../components/SceneCard/SceneCard';
import styles from './Workspace.module.css';

interface Project {
  id: string;
  name: string;
  scenes: Scene[];
}

export default function Workspace() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t } = useI18n();

  const [projectName, setProjectName] = useState('');
  const [scenes, setScenes] = useState<Scene[]>([]);
  const [currentStep, setCurrentStep] = useState(1);
  const [selectedScene, setSelectedScene] = useState<Scene | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  // Suppress unused variable warning — selectedScene will be used in Task 10 (drawer)
  void selectedScene;

  const fetchProject = useCallback(async (showLoading = false) => {
    try {
      if (showLoading) setLoading(true);
      setError('');
      const data = await api.get<Project>(`/api/projects/${id}`);
      setProjectName(data.name);
      setScenes(data.scenes || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      if (showLoading) setLoading(false);
    }
  }, [id, t]);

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

  const sceneCounts: Record<number, { total: number; completed: number }> = {};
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
          <StepBar
            activeStep={currentStep}
            onStepClick={setCurrentStep}
            sceneCounts={sceneCounts}
          />
          <div className={styles.grid}>
            {scenes.map(scene => (
              <SceneCard
                key={scene.scene_number}
                scene={scene}
                currentStep={currentStep}
                onClick={() => setSelectedScene(scene)}
              />
            ))}
          </div>
        </>
      )}
    </div>
  );
}
