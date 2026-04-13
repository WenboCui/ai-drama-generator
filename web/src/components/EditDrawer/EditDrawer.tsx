import { useState, useRef } from 'react';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import type { Scene } from '../SceneCard/SceneCard';
import styles from './EditDrawer.module.css';

interface Character {
  id: string;
  name: string;
  description: string;
  reference_images: string[];
}

interface EditDrawerProps {
  scene: Scene;
  currentStep: number;
  characters: Character[];
  projectId: string;
  onClose: () => void;
  onUpdate: () => void;
}

export default function EditDrawer({
  scene,
  currentStep,
  characters,
  projectId,
  onClose,
  onUpdate,
}: EditDrawerProps) {
  const sceneNum = scene.scene_number;
  const sceneLabel = sceneNum < 10 ? `Scene #0${sceneNum}` : `Scene #${sceneNum}`;

  return (
    <>
      <div className={styles.overlay} onClick={onClose} />
      <div className={styles.drawer}>
        <button className={styles.closeBtn} onClick={onClose}>
          &times;
        </button>
        <div className={styles.title}>{sceneLabel}</div>
        <div className={styles.divider} />

        {currentStep === 1 && (
          <Step1Content
            scene={scene}
            characters={characters}
            projectId={projectId}
            sceneNum={sceneNum}
            onUpdate={onUpdate}
          />
        )}
        {currentStep === 2 && (
          <Step2Content
            scene={scene}
            characters={characters}
            projectId={projectId}
            sceneNum={sceneNum}
            onUpdate={onUpdate}
          />
        )}
        {currentStep === 3 && (
          <Step3Content
            scene={scene}
            projectId={projectId}
            sceneNum={sceneNum}
            onUpdate={onUpdate}
          />
        )}
        {currentStep === 4 && (
          <Step4Content
            scene={scene}
            projectId={projectId}
            sceneNum={sceneNum}
            onUpdate={onUpdate}
          />
        )}
        {currentStep === 5 && (
          <Step5Content
            scene={scene}
            projectId={projectId}
            sceneNum={sceneNum}
            onUpdate={onUpdate}
          />
        )}
      </div>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Step 1: Storyboard                                                  */
/* ------------------------------------------------------------------ */

function Step1Content({
  scene,
  characters,
  projectId,
  sceneNum,
  onUpdate,
}: {
  scene: Scene;
  characters: Character[];
  projectId: string;
  sceneNum: number;
  onUpdate: () => void;
}) {
  const { t } = useI18n();
  const [description, setDescription] = useState(scene.step1?.shot_description || '');
  const [selectedChars, setSelectedChars] = useState<string[]>(
    (scene.step1 as any)?.characters_in_shot || [],
  );
  const [busy, setBusy] = useState(false);
  const [imgGenStatus, setImgGenStatus] = useState<'idle' | 'generating' | 'done'>(
    (scene.step2 as any)?.status === 'completed' ? 'done' : 'idle'
  );

  const toggleChar = (name: string) => {
    setSelectedChars(prev =>
      prev.includes(name) ? prev.filter(c => c !== name) : [...prev, name],
    );
  };

  const handleRegenerate = async () => {
    try {
      setBusy(true);
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step1`);
      onUpdate();
    } catch {
      /* handled by toast in parent */
    } finally {
      setBusy(false);
    }
  };

  const handleSave = async () => {
    try {
      setBusy(true);
      await api.put(`/api/projects/${projectId}/scenes/${sceneNum}`, {
        step1: {
          shot_description: description,
          characters_in_shot: selectedChars,
        },
      });
      onUpdate();
    } catch {
      /* handled by toast in parent */
    } finally {
      setBusy(false);
    }
  };

  const handleGenerateImage = async () => {
    try {
      setImgGenStatus('generating');
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step2`);
      setImgGenStatus('done');
      onUpdate();
    } catch {
      setImgGenStatus('idle');
    }
  };

  const imgGenLabel = imgGenStatus === 'generating'
    ? t('loading')
    : imgGenStatus === 'done'
    ? `${t('completed')} - ${t('scene_images')}`
    : t('generate_scene_image');

  return (
    <>
      <div className={styles.label}>{t('description')}</div>
      <textarea
        className={styles.textarea}
        value={description}
        onChange={e => setDescription(e.target.value)}
        rows={5}
      />

      <div className={styles.label}>{t('characters')}</div>
      <div className={styles.charChips}>
        {characters.map(char => (
          <button
            key={char.id}
            className={`${styles.chip} ${selectedChars.includes(char.name) ? styles.chipSelected : ''}`}
            onClick={() => toggleChar(char.name)}
          >
            {char.name}
          </button>
        ))}
      </div>

      <div className={styles.btnRow}>
        <button className={styles.btnPrimary} onClick={handleSave} disabled={busy}>
          {t('save')}
        </button>
        <button className={styles.btnGhost} onClick={handleRegenerate} disabled={busy}>
          {t('regenerate')}
        </button>
      </div>

      <div className={styles.divider} />

      <div className={styles.label}>{t('next_step')}</div>
      <button
        className={imgGenStatus === 'done' ? styles.btnDone : styles.btnAdvance}
        onClick={handleGenerateImage}
        disabled={imgGenStatus === 'generating'}
      >
        {imgGenLabel}
      </button>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Step 2: Scene Image                                                 */
/* ------------------------------------------------------------------ */

function Step2Content({
  scene,
  characters,
  projectId,
  sceneNum,
  onUpdate,
}: {
  scene: Scene;
  characters: Character[];
  projectId: string;
  sceneNum: number;
  onUpdate: () => void;
}) {
  const { t } = useI18n();
  const [prompt, setPrompt] = useState(
    (scene.step1 as any)?.image_prompt || (scene.step1 as any)?.shot_description || ''
  );
  const [busy, setBusy] = useState(false);
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [advanceStatus, setAdvanceStatus] = useState<'idle' | 'generating' | 'done'>(
    (scene.step3 as any)?.status === 'completed' ? 'done' : 'idle'
  );

  const charsInShot: string[] = (scene.step1 as any)?.characters_in_shot || [];

  const handleGenerate = async () => {
    try {
      setBusy(true);
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step2`);
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  const handleFileSelect = (file: File) => {
    // Reference image upload endpoint not yet implemented
    console.log('Reference image upload:', file.name, `for project ${projectId}, scene ${sceneNum}`);
  };

  const handleAdvance = async () => {
    try {
      setAdvanceStatus('generating');
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step3`);
      setAdvanceStatus('done');
      onUpdate();
    } catch {
      setAdvanceStatus('idle');
    }
  };

  const advanceLabel = advanceStatus === 'generating'
    ? t('loading')
    : advanceStatus === 'done'
    ? `${t('completed')} - ${t('dialogue')}`
    : t('generate_dialogue');

  return (
    <>
      <div className={styles.label}>{t('description')}</div>
      <textarea
        className={styles.textarea}
        value={prompt}
        onChange={e => setPrompt(e.target.value)}
        rows={4}
      />

      <div className={styles.label}>{t('characters')}</div>
      <div className={styles.charChips}>
        {charsInShot.map(name => (
          <span key={name} className={`${styles.chip} ${styles.chipSelected}`}>
            {name}
          </span>
        ))}
        {charsInShot.length === 0 && (
          <span className={styles.chip}>--</span>
        )}
      </div>

      <div className={styles.label}>{t('reference_images')}</div>
      <div className={styles.dropArea} onClick={() => fileRef.current?.click()}>
        {t('upload_image')}
        <input
          ref={fileRef}
          className={styles.hiddenInput}
          type="file"
          accept="image/*"
          onChange={e => {
            const file = e.target.files?.[0];
            if (file) {
              handleFileSelect(file);
              e.target.value = '';
            }
          }}
        />
      </div>

      {/* Suppress unused characters warning */}
      {false && characters}

      {scene.step2?.image_path && (
        <img
          className={styles.imagePreview}
          src={scene.step2.image_path}
          alt={`Scene ${sceneNum}`}
        />
      )}

      <div className={styles.btnRow}>
        <button className={styles.btnPrimary} onClick={handleGenerate} disabled={busy}>
          {t('generate')} {t('scene_images')}
        </button>
      </div>

      <div className={styles.divider} />

      <div className={styles.label}>{t('next_step')}</div>
      <button
        className={advanceStatus === 'done' ? styles.btnDone : styles.btnAdvance}
        onClick={handleAdvance}
        disabled={advanceStatus === 'generating'}
      >
        {advanceLabel}
      </button>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Step 3: Dialogue                                                    */
/* ------------------------------------------------------------------ */

function Step3Content({
  scene,
  projectId,
  sceneNum,
  onUpdate,
}: {
  scene: Scene;
  projectId: string;
  sceneNum: number;
  onUpdate: () => void;
}) {
  const { t } = useI18n();

  // The server may return dialogue as an array at step3.dialogue (array of {character, line})
  // or as step3.dialogue.lines (array of {character, text}).
  // Normalize to "character: text" lines.
  const dialogueLines = (() => {
    const d = scene.step3?.dialogue;
    if (!d) return '';
    // Handle array directly on step3.dialogue (server mock returns this)
    const arr = Array.isArray(d) ? d : (d as any).lines;
    if (!Array.isArray(arr)) return '';
    return arr
      .map((l: any) => `${l.character}: ${l.text || l.line || ''}`)
      .join('\n');
  })();

  const [text, setText] = useState(dialogueLines);
  const [busy, setBusy] = useState(false);
  const [advanceStatus, setAdvanceStatus] = useState<'idle' | 'generating' | 'done'>(
    (scene.step4 as any)?.status === 'completed' ? 'done' : 'idle'
  );

  const handleRegenerate = async () => {
    try {
      setBusy(true);
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step3`);
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  const handleSave = async () => {
    try {
      setBusy(true);
      const lines = text
        .split('\n')
        .filter(l => l.trim())
        .map(l => {
          const colonIdx = l.indexOf(':');
          if (colonIdx === -1) return { character: 'narrator', line: l.trim() };
          return {
            character: l.slice(0, colonIdx).trim(),
            line: l.slice(colonIdx + 1).trim(),
          };
        });
      await api.put(`/api/projects/${projectId}/scenes/${sceneNum}`, {
        step3: { dialogue: lines },
      });
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  const handleAdvance = async () => {
    try {
      setAdvanceStatus('generating');
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step4`);
      setAdvanceStatus('done');
      onUpdate();
    } catch {
      setAdvanceStatus('idle');
    }
  };

  const advanceLabel = advanceStatus === 'generating'
    ? t('loading')
    : advanceStatus === 'done'
    ? `${t('completed')} - ${t('video_prompts')}`
    : t('generate_video_prompt');

  return (
    <>
      <div className={styles.label}>{t('dialogue')}</div>
      <textarea
        className={styles.textarea}
        value={text}
        onChange={e => setText(e.target.value)}
        rows={8}
      />

      <div className={styles.btnRow}>
        <button className={styles.btnPrimary} onClick={handleSave} disabled={busy}>
          {t('save')}
        </button>
        <button className={styles.btnGhost} onClick={handleRegenerate} disabled={busy}>
          {t('regenerate')}
        </button>
      </div>

      <div className={styles.divider} />

      <div className={styles.label}>{t('next_step')}</div>
      <button
        className={advanceStatus === 'done' ? styles.btnDone : styles.btnAdvance}
        onClick={handleAdvance}
        disabled={advanceStatus === 'generating'}
      >
        {advanceLabel}
      </button>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Step 4: Video Prompt                                                */
/* ------------------------------------------------------------------ */

function Step4Content({
  scene,
  projectId,
  sceneNum,
  onUpdate,
}: {
  scene: Scene;
  projectId: string;
  sceneNum: number;
  onUpdate: () => void;
}) {
  const { t } = useI18n();
  const [prompt, setPrompt] = useState(scene.step4?.video_prompt || '');
  const [busy, setBusy] = useState(false);
  const [advanceStatus, setAdvanceStatus] = useState<'idle' | 'generating' | 'done'>(
    (scene.step5 as any)?.status === 'completed' ? 'done' : 'idle'
  );

  const handleRegenerate = async () => {
    try {
      setBusy(true);
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step4`);
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  const handleSave = async () => {
    try {
      setBusy(true);
      await api.put(`/api/projects/${projectId}/scenes/${sceneNum}`, {
        step4: { video_prompt: prompt },
      });
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  const handleAdvance = async () => {
    try {
      setAdvanceStatus('generating');
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step5`);
      setAdvanceStatus('done');
      onUpdate();
    } catch {
      setAdvanceStatus('idle');
    }
  };

  const advanceLabel = advanceStatus === 'generating'
    ? t('loading')
    : advanceStatus === 'done'
    ? `${t('completed')} - ${t('video')}`
    : t('generate_video');

  return (
    <>
      <div className={styles.label}>{t('video_prompts')}</div>
      <textarea
        className={styles.textarea}
        value={prompt}
        onChange={e => setPrompt(e.target.value)}
        rows={6}
      />

      <div className={styles.btnRow}>
        <button className={styles.btnPrimary} onClick={handleSave} disabled={busy}>
          {t('save')}
        </button>
        <button className={styles.btnGhost} onClick={handleRegenerate} disabled={busy}>
          {t('regenerate')}
        </button>
      </div>

      <div className={styles.divider} />

      <div className={styles.label}>{t('next_step')}</div>
      <button
        className={advanceStatus === 'done' ? styles.btnDone : styles.btnAdvance}
        onClick={handleAdvance}
        disabled={advanceStatus === 'generating'}
      >
        {advanceLabel}
      </button>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Step 5: Video                                                       */
/* ------------------------------------------------------------------ */

function Step5Content({
  scene,
  projectId,
  sceneNum,
  onUpdate,
}: {
  scene: Scene;
  projectId: string;
  sceneNum: number;
  onUpdate: () => void;
}) {
  const { t } = useI18n();
  // Build the full step4 JSON for display/editing
  const step4Data = scene.step4 || {};
  const [jsonText, setJsonText] = useState(JSON.stringify(step4Data, null, 2));
  const [busy, setBusy] = useState(false);

  const imagePath = (scene.step2 as any)?.image_path || '';

  const handleRegenerate = async () => {
    try {
      setBusy(true);
      await api.post(`/api/projects/${projectId}/scenes/${sceneNum}/generate/step5`);
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  const handleSavePrompt = async () => {
    try {
      setBusy(true);
      const parsed = JSON.parse(jsonText);
      await api.put(`/api/projects/${projectId}/scenes/${sceneNum}`, {
        step4: parsed,
      });
      onUpdate();
    } catch {
      /* handled by toast */
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      {/* Scene image (first frame) */}
      {imagePath && (
        <>
          <div className={styles.label}>{t('scene_images')} ({t('video')} {t('reference_images')})</div>
          <img className={styles.imagePreview} src={imagePath} alt={`Scene ${sceneNum}`} />
        </>
      )}

      {/* Video prompt JSON (editable) */}
      <div className={styles.label}>{t('video_prompts')} JSON</div>
      <textarea
        className={styles.textarea}
        value={jsonText}
        onChange={e => setJsonText(e.target.value)}
        rows={10}
        spellCheck={false}
        style={{ fontFamily: 'var(--font-body)', fontSize: '11px' }}
      />

      <div className={styles.divider} />

      {/* Video result */}
      {scene.step5?.video_path && (
        <>
          <div className={styles.label}>{t('video')}</div>
          <video
            className={styles.videoPlayer}
            src={scene.step5.video_path}
            controls
          />
        </>
      )}

      <div className={styles.btnRow}>
        <button className={styles.btnPrimary} onClick={handleSavePrompt} disabled={busy}>
          {t('save')}
        </button>
        <button className={styles.btnGhost} onClick={handleRegenerate} disabled={busy}>
          {t('regenerate')}
        </button>
        {scene.step5?.video_path && (
          <a
            className={styles.btnGhost}
            href={scene.step5.video_path}
            download={`scene_${sceneNum}.mp4`}
            style={{ textAlign: 'center', textDecoration: 'none' }}
          >
            {t('download')}
          </a>
        )}
      </div>
    </>
  );
}
