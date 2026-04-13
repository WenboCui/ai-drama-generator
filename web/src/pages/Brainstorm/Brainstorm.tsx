import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import styles from './Brainstorm.module.css';

interface Message {
  role: 'assistant' | 'user';
  content: string;
}

interface CharacterBrief {
  name: string;
  type: string;
  gender: string;
  personality: string;
  appearance_notes: string;
  voice_direction?: string;
}

interface ProjectBrief {
  title: string;
  category_id: string;
  synopsis: string;
  characters: CharacterBrief[];
  visual_style: string;
  mood: string;
  target_scene_count: number;
  reference_summary: string;
  user_notes: string;
}

interface BrainstormSession {
  status: string;
  messages: Message[];
  project_brief?: ProjectBrief;
}

function parseOptions(text: string): { message: string; options: string[] } {
  const optionRegex = /\[([^\]]+)\]/g;
  const options: string[] = [];
  let match;
  while ((match = optionRegex.exec(text)) !== null) {
    options.push(match[1]);
  }
  const message = text.replace(optionRegex, '').trim();
  return { message, options };
}

type View = 'chat' | 'review';

export default function Brainstorm() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t } = useI18n();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const [session, setSession] = useState<BrainstormSession | null>(null);
  const [view, setView] = useState<View>('chat');
  const [copyViral, setCopyViral] = useState(false);
  const [referenceText, setReferenceText] = useState('');
  const [adaptationNotes, setAdaptationNotes] = useState('');
  const [inputText, setInputText] = useState('');
  const [selectedOptions, setSelectedOptions] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  // Brief editing state
  const [editBrief, setEditBrief] = useState<ProjectBrief | null>(null);
  const [showJson, setShowJson] = useState(false);
  const [jsonText, setJsonText] = useState('');

  useEffect(() => {
    const fetchSession = async () => {
      try {
        setLoading(true);
        const data = await api.get<BrainstormSession>(`/api/projects/${id}/brainstorm`);
        if (data && data.messages && data.messages.length > 0) {
          setSession(data);
          if (data.status === 'completed' && data.project_brief) {
            setEditBrief(data.project_brief);
            setJsonText(JSON.stringify(data.project_brief, null, 2));
            setView('review');
          } else {
            setView('chat');
          }
        }
      } catch {
        // No existing session
      } finally {
        setLoading(false);
      }
    };
    fetchSession();
  }, [id]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [session?.messages]);

  const handleStart = async () => {
    try {
      setSending(true);
      setError('');
      const data = await api.post<BrainstormSession>(`/api/projects/${id}/brainstorm/start`, {
        reference_text: copyViral ? referenceText : '',
        adaptation_notes: copyViral ? adaptationNotes : '',
      });
      setSession(data);
      setView('chat');
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setSending(false);
    }
  };

  const handleReply = async (content: string) => {
    if (!content.trim() || sending) return;
    try {
      setSending(true);
      setError('');
      setInputText('');
      setSelectedOptions([]);
      const data = await api.post<BrainstormSession>(`/api/projects/${id}/brainstorm/reply`, {
        content,
      });
      setSession(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setSending(false);
    }
  };

  const toggleOption = (opt: string) => {
    setSelectedOptions(prev =>
      prev.includes(opt) ? prev.filter(o => o !== opt) : [...prev, opt]
    );
  };

  const handleGenerateBrief = async () => {
    try {
      setSending(true);
      setError('');
      const data = await api.post<BrainstormSession>(`/api/projects/${id}/brainstorm/generate`);
      setSession(data);
      if (data.project_brief) {
        setEditBrief(data.project_brief);
        setJsonText(JSON.stringify(data.project_brief, null, 2));
        setView('review');
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setSending(false);
    }
  };

  const handleConfirmAndGenerate = async () => {
    if (!editBrief) return;
    try {
      setSending(true);
      setError('');
      // Save the edited brief back to the project
      await api.patch(`/api/projects/${id}`, {
        original_script: editBrief.synopsis,
      });
      // Save brief to brainstorm session
      if (session) {
        session.project_brief = editBrief;
        // The brief is already saved on the server from generate step
      }
      navigate(`/project/${id}/characters`);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setSending(false);
    }
  };

  const handleSend = () => {
    const parts: string[] = [];
    if (selectedOptions.length > 0) {
      parts.push(selectedOptions.join(', '));
    }
    if (inputText.trim()) {
      parts.push(inputText.trim());
    }
    const combined = parts.join(' — ');
    if (combined) {
      handleReply(combined);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleBriefFieldChange = (field: keyof ProjectBrief, value: string | number) => {
    if (!editBrief) return;
    setEditBrief({ ...editBrief, [field]: value });
    setJsonText(JSON.stringify({ ...editBrief, [field]: value }, null, 2));
  };

  const handleJsonChange = (text: string) => {
    setJsonText(text);
    try {
      const parsed = JSON.parse(text);
      setEditBrief(parsed);
    } catch {
      // Invalid JSON, just update text, don't update editBrief
    }
  };

  if (loading) {
    return <div className={styles.center}>{t('loading')}</div>;
  }

  // === VIEW: Brief Review ===
  if (view === 'review' && editBrief) {
    return (
      <div className={styles.page}>
        <div className={styles.toolbar}>
          <button className={styles.backBtn} onClick={() => setView('chat')}>
            {t('back_to_chat')}
          </button>
          <span className={styles.projectName}>{t('review_brief')}</span>
        </div>
        {error && <div className={styles.error} style={{ padding: '0 32px' }}>{error}</div>}
        <div className={styles.briefSection}>
          <div className={styles.briefForm}>
            <label className={styles.briefLabel}>{t('brief_title')}</label>
            <input
              className={styles.briefInput}
              value={editBrief.title}
              onChange={e => handleBriefFieldChange('title', e.target.value)}
            />

            <label className={styles.briefLabel}>{t('brief_synopsis')}</label>
            <textarea
              className={styles.briefTextarea}
              value={editBrief.synopsis}
              onChange={e => handleBriefFieldChange('synopsis', e.target.value)}
              rows={3}
            />

            <label className={styles.briefLabel}>{t('brief_visual_style')}</label>
            <input
              className={styles.briefInput}
              value={editBrief.visual_style}
              onChange={e => handleBriefFieldChange('visual_style', e.target.value)}
            />

            <label className={styles.briefLabel}>{t('brief_mood')}</label>
            <input
              className={styles.briefInput}
              value={editBrief.mood}
              onChange={e => handleBriefFieldChange('mood', e.target.value)}
            />

            <label className={styles.briefLabel}>{t('brief_scene_count')}</label>
            <input
              className={styles.briefInput}
              type="number"
              value={editBrief.target_scene_count}
              onChange={e => handleBriefFieldChange('target_scene_count', parseInt(e.target.value) || 0)}
            />

            <label className={styles.briefLabel}>{t('brief_characters')}</label>
            <div className={styles.briefCharacters}>
              {editBrief.characters.map((char, i) => (
                <div key={i} className={styles.briefCharCard}>
                  <strong>{char.name}</strong> ({char.type}) — {char.personality}
                  <div className={styles.briefCharDetail}>{char.appearance_notes}</div>
                </div>
              ))}
            </div>

            <label className={styles.briefLabel}>{t('brief_reference')}</label>
            <textarea
              className={styles.briefTextarea}
              value={editBrief.reference_summary}
              onChange={e => handleBriefFieldChange('reference_summary', e.target.value)}
              rows={2}
            />

            <label className={styles.briefLabel}>{t('brief_notes')}</label>
            <textarea
              className={styles.briefTextarea}
              value={editBrief.user_notes}
              onChange={e => handleBriefFieldChange('user_notes', e.target.value)}
              rows={2}
            />
          </div>

          <div className={styles.jsonToggle}>
            <button className={styles.jsonToggleBtn} onClick={() => setShowJson(!showJson)}>
              {showJson ? t('hide_json') : t('show_json')}
            </button>
          </div>

          {showJson && (
            <textarea
              className={styles.jsonEditor}
              value={jsonText}
              onChange={e => handleJsonChange(e.target.value)}
              rows={20}
              spellCheck={false}
            />
          )}

          <div className={styles.briefActions}>
            <button
              className={styles.generateBtn}
              onClick={handleConfirmAndGenerate}
              disabled={sending}
            >
              {sending ? t('loading') : t('confirm_generate')}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // === VIEW: Chat (with reference panel) ===
  return (
    <div className={styles.page}>
      <div className={styles.toolbar}>
        <button className={styles.backBtn} onClick={() => navigate('/')}>
          {t('back')}
        </button>
        <span className={styles.projectName}>{t('brainstorm')}</span>
      </div>

      {error && <div className={styles.error} style={{ padding: '0 32px' }}>{error}</div>}

      {/* Reference section with checkbox toggle */}
      <div className={styles.referenceSection}>
        <label className={styles.checkboxLabel}>
          <input
            type="checkbox"
            checked={copyViral}
            onChange={e => setCopyViral(e.target.checked)}
            className={styles.checkbox}
          />
          {t('copy_viral')}
        </label>
        <div className={copyViral ? styles.referenceFields : styles.referenceFieldsDisabled}>
          <textarea
            className={styles.textarea}
            placeholder={t('reference_text')}
            value={referenceText}
            onChange={e => setReferenceText(e.target.value)}
            rows={5}
            disabled={!copyViral}
          />
          <textarea
            className={styles.textarea}
            placeholder={t('adaptation_notes')}
            value={adaptationNotes}
            onChange={e => setAdaptationNotes(e.target.value)}
            rows={3}
            disabled={!copyViral}
          />
        </div>
        {!session && (
          <button
            className={styles.startBtn}
            onClick={handleStart}
            disabled={sending || (copyViral && !referenceText.trim())}
          >
            {sending ? t('loading') : t('start_brainstorm')}
          </button>
        )}
      </div>

      <div className={styles.chatArea}>
        <div className={styles.messages}>
          {session?.messages.map((msg, idx) => {
            if (msg.role === 'assistant') {
              const { message, options } = parseOptions(msg.content);
              const isLast = idx === (session?.messages.length ?? 0) - 1;
              return (
                <div key={idx} className={`${styles.message} ${styles.messageAssistant}`}>
                  <div className={`${styles.messageBubble} ${styles.bubbleAssistant}`}>
                    {message}
                  </div>
                  {isLast && options.length > 0 && (
                    <div className={styles.options}>
                      {options.map((opt, oi) => (
                        <button
                          key={oi}
                          className={`${styles.optionBtn} ${selectedOptions.includes(opt) ? styles.optionSelected : ''}`}
                          onClick={() => toggleOption(opt)}
                          disabled={sending}
                        >
                          {opt}
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              );
            }
            return (
              <div key={idx} className={`${styles.message} ${styles.messageUser}`}>
                <div className={`${styles.messageBubble} ${styles.bubbleUser}`}>
                  {msg.content}
                </div>
              </div>
            );
          })}
          <div ref={messagesEndRef} />
        </div>
      </div>

      <div className={styles.inputBar}>
        <input
          className={styles.inputText}
          type="text"
          value={inputText}
          onChange={e => setInputText(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder={t('send')}
          disabled={sending}
        />
        <button
          className={styles.sendBtn}
          onClick={handleSend}
          disabled={(!inputText.trim() && selectedOptions.length === 0) || sending}
        >
          {t('send')}
        </button>
      </div>

      <div className={styles.generateBar}>
        <div />
        <button
          className={styles.generateBtn}
          onClick={handleGenerateBrief}
          disabled={sending}
        >
          {sending ? t('loading') : t('generate_storyboard_btn')}
        </button>
      </div>
    </div>
  );
}
