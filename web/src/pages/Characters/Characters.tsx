import { useState, useEffect, useRef, type FormEvent } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import styles from './Characters.module.css';

interface Character {
  id: string;
  name: string;
  description: string;
  reference_images: string[];
}

interface Project {
  id: string;
  name: string;
  characters: Character[];
}

export default function Characters() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const { t } = useI18n();

  const [characters, setCharacters] = useState<Character[]>([]);
  const [projectName, setProjectName] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showAddForm, setShowAddForm] = useState(false);
  const [editingChar, setEditingChar] = useState<string | null>(null);
  const [newName, setNewName] = useState('');
  const [newDescription, setNewDescription] = useState('');
  const [editName, setEditName] = useState('');
  const [editDescription, setEditDescription] = useState('');

  const fileInputRefs = useRef<Record<string, HTMLInputElement | null>>({});

  const fetchProject = async () => {
    try {
      setLoading(true);
      setError('');
      const data = await api.get<Project>(`/api/projects/${id}`);
      setProjectName(data.name);
      setCharacters(data.characters || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProject();
  }, [id]); // eslint-disable-line react-hooks/exhaustive-deps

  const handleAdd = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.post(`/api/projects/${id}/characters`, {
        name: newName,
        description: newDescription,
      });
      setNewName('');
      setNewDescription('');
      setShowAddForm(false);
      await fetchProject();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const handleEdit = async (charId: string) => {
    try {
      await api.put(`/api/projects/${id}/characters/${charId}`, {
        name: editName,
        description: editDescription,
      });
      setEditingChar(null);
      await fetchProject();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const handleDelete = async (charId: string) => {
    if (!window.confirm(t('confirm_delete'))) return;
    try {
      await api.delete(`/api/projects/${id}/characters/${charId}`);
      await fetchProject();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const handleImageUpload = async (charId: string, file: File) => {
    try {
      await api.upload(`/api/projects/${id}/characters/${charId}/images`, file);
      await fetchProject();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const startEditing = (char: Character) => {
    setEditingChar(char.id);
    setEditName(char.name);
    setEditDescription(char.description);
  };

  if (loading) {
    return <div className={styles.center}>{t('loading')}</div>;
  }

  return (
    <div className={styles.page}>
      <div className={styles.topBar}>
        <div>
          <button className={styles.backBtn} onClick={() => navigate('/')}>
            {t('back')}
          </button>
          <span className={styles.title}> {projectName} - {t('characters')}</span>
        </div>
        <div className={styles.topActions}>
          <button
            className={styles.addBtn}
            onClick={() => setShowAddForm(!showAddForm)}
          >
            + {t('add_character')}
          </button>
          <button
            className={styles.workspaceBtn}
            onClick={() => navigate(`/project/${id}/workspace`)}
          >
            {t('enter_workspace')}
          </button>
        </div>
      </div>

      {error && <div className={styles.error}>{error}</div>}

      {showAddForm && (
        <form className={styles.addForm} onSubmit={handleAdd}>
          <input
            className={styles.input}
            type="text"
            placeholder={t('character_name')}
            value={newName}
            onChange={e => setNewName(e.target.value)}
            required
          />
          <textarea
            className={styles.textarea}
            placeholder={t('description')}
            value={newDescription}
            onChange={e => setNewDescription(e.target.value)}
            rows={3}
          />
          <div className={styles.formActions}>
            <button className={styles.submitBtn} type="submit">
              {t('add_character')}
            </button>
            <button
              className={styles.cancelBtn}
              type="button"
              onClick={() => setShowAddForm(false)}
            >
              {t('cancel')}
            </button>
          </div>
        </form>
      )}

      {characters.length === 0 ? (
        <div className={styles.empty}>
          <p>{t('no_characters')}</p>
        </div>
      ) : (
        <div className={styles.grid}>
          {characters.map(char => (
            <div key={char.id} className={styles.card}>
              {editingChar === char.id ? (
                <>
                  <input
                    className={styles.input}
                    type="text"
                    value={editName}
                    onChange={e => setEditName(e.target.value)}
                    required
                  />
                  <textarea
                    className={styles.textarea}
                    value={editDescription}
                    onChange={e => setEditDescription(e.target.value)}
                    rows={2}
                  />
                  <div className={styles.formActions}>
                    <button
                      className={styles.submitBtn}
                      type="button"
                      onClick={() => handleEdit(char.id)}
                    >
                      {t('save')}
                    </button>
                    <button
                      className={styles.cancelBtn}
                      type="button"
                      onClick={() => setEditingChar(null)}
                    >
                      {t('cancel')}
                    </button>
                  </div>
                </>
              ) : (
                <>
                  <div className={styles.charName}>{char.name}</div>
                  {char.description && (
                    <div className={styles.description}>{char.description}</div>
                  )}
                </>
              )}

              {char.reference_images.length > 0 && (
                <div className={styles.images}>
                  {char.reference_images.map((url, idx) => (
                    <img
                      key={idx}
                      src={url}
                      alt={`${char.name} ref ${idx + 1}`}
                      className={styles.thumbnail}
                    />
                  ))}
                </div>
              )}

              <div
                className={styles.uploadArea}
                onClick={() => fileInputRefs.current[char.id]?.click()}
              >
                {t('upload_image')}
                <input
                  ref={el => { fileInputRefs.current[char.id] = el; }}
                  className={styles.hiddenInput}
                  type="file"
                  accept="image/*"
                  onChange={e => {
                    const file = e.target.files?.[0];
                    if (file) {
                      handleImageUpload(char.id, file);
                      e.target.value = '';
                    }
                  }}
                />
              </div>

              {editingChar !== char.id && (
                <div className={styles.actions}>
                  <button
                    className={styles.editBtn}
                    onClick={() => startEditing(char)}
                  >
                    {t('edit_character')}
                  </button>
                  <button
                    className={styles.deleteBtn}
                    onClick={() => handleDelete(char.id)}
                  >
                    {t('delete_character')}
                  </button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
