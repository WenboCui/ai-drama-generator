import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import styles from './Brainstorm.module.css';

interface Message {
  role: 'assistant' | 'user';
  content: string;
}

interface BrainstormSession {
  status: string;
  messages: Message[];
  project_brief?: string;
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

export default function Brainstorm() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t } = useI18n();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const [session, setSession] = useState<BrainstormSession | null>(null);
  const [referenceText, setReferenceText] = useState('');
  const [adaptationNotes, setAdaptationNotes] = useState('');
  const [inputText, setInputText] = useState('');
  const [selectedOptions, setSelectedOptions] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchSession = async () => {
      try {
        setLoading(true);
        const data = await api.get<BrainstormSession>(`/api/projects/${id}/brainstorm`);
        if (data && data.messages && data.messages.length > 0) {
          setSession(data);
        }
      } catch {
        // No existing session — that's fine, show reference input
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
    if (!referenceText.trim()) return;
    try {
      setSending(true);
      setError('');
      const data = await api.post<BrainstormSession>(`/api/projects/${id}/brainstorm/start`, {
        reference_text: referenceText,
        adaptation_notes: adaptationNotes,
      });
      setSession(data);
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

  const handleGenerate = async () => {
    try {
      setSending(true);
      setError('');
      await api.post(`/api/projects/${id}/brainstorm/generate`);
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

  if (loading) {
    return <div className={styles.center}>{t('loading')}</div>;
  }

  return (
    <div className={styles.page}>
      <div className={styles.toolbar}>
        <button className={styles.backBtn} onClick={() => navigate('/')}>
          {t('back')}
        </button>
        <span className={styles.projectName}>{t('brainstorm')}</span>
      </div>

      {error && <div className={styles.error} style={{ padding: '0 32px' }}>{error}</div>}

      {!session ? (
        <div className={styles.referenceSection}>
          <div className={styles.referenceTitle}>{t('brainstorm')}</div>
          <textarea
            className={styles.textarea}
            placeholder={t('reference_text')}
            value={referenceText}
            onChange={e => setReferenceText(e.target.value)}
            rows={8}
          />
          <textarea
            className={styles.textarea}
            placeholder={t('adaptation_notes')}
            value={adaptationNotes}
            onChange={e => setAdaptationNotes(e.target.value)}
            rows={4}
          />
          <button
            className={styles.startBtn}
            onClick={handleStart}
            disabled={!referenceText.trim() || sending}
          >
            {sending ? t('loading') : t('start_brainstorm')}
          </button>
        </div>
      ) : (
        <>
          <div className={styles.chatArea}>
            <div className={styles.messages}>
              {session.messages.map((msg, idx) => {
                if (msg.role === 'assistant') {
                  const { message, options } = parseOptions(msg.content);
                  const isLast = idx === session.messages.length - 1;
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
              onClick={handleGenerate}
              disabled={sending}
            >
              {sending ? t('loading') : t('generate_storyboard_btn')}
            </button>
          </div>
        </>
      )}
    </div>
  );
}
