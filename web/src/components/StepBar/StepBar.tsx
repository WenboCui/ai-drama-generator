import { useI18n } from '../../contexts/I18nContext';
import styles from './StepBar.module.css';

const STEP_LABELS: Record<number, string> = {
  0: 'brainstorm',
  1: 'storyboard',
  2: 'scene_images',
  3: 'dialogue',
  4: 'video_prompts',
  5: 'video',
};

interface StepBarProps {
  activeStep: number;
  onStepClick: (step: number) => void;
  sceneCounts: Record<number, { total: number; completed: number }>;
}

export default function StepBar({ activeStep, onStepClick, sceneCounts }: StepBarProps) {
  const { t } = useI18n();

  return (
    <div className={styles.stepBar}>
      {[0, 1, 2, 3, 4, 5].map((step, idx) => (
        <span key={step} style={{ display: 'contents' }}>
          {idx > 0 && <div className={styles.connector} />}
          <button
            className={`${styles.step} ${activeStep === step ? styles.active : ''}`}
            onClick={() => onStepClick(step)}
          >
            {step}. {t(STEP_LABELS[step])}
            {sceneCounts[step] && (
              <span className={styles.badge}>
                {sceneCounts[step].completed}/{sceneCounts[step].total}
              </span>
            )}
          </button>
        </span>
      ))}
    </div>
  );
}
