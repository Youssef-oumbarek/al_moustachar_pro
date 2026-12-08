import React, { useState } from 'react';
import { AlertTriangle, Send, Scale, BookOpen, CheckCircle, ChevronDown, ChevronUp, Sparkles, RefreshCw } from 'lucide-react';
import { ChatMessage, Language } from '../types';
import { api } from '../services/api';

interface LegalChatProps {
  language: Language;
}

type AssistantBlock =
  | { type: 'paragraph' | 'quote'; text: string }
  | { type: 'heading'; text: string; level: number }
  | { type: 'list'; ordered: boolean; items: string[] }
  | { type: 'code'; text: string };

const renderInlineMarkdown = (text: string): React.ReactNode[] =>
  text.split(/(\*\*[^*]+\*\*|__[^_]+__|`[^`]+`|\*[^*\n]+\*|_[^_\n]+_)/g).map((part, index) => {
    if ((part.startsWith('**') && part.endsWith('**')) || (part.startsWith('__') && part.endsWith('__'))) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith('`') && part.endsWith('`')) {
      return <code key={index}>{part.slice(1, -1)}</code>;
    }
    if ((part.startsWith('*') && part.endsWith('*')) || (part.startsWith('_') && part.endsWith('_'))) {
      return <em key={index}>{part.slice(1, -1)}</em>;
    }
    return part;
  });

const renderAssistantMarkdown = (content: string): React.ReactNode => {
  const blocks: AssistantBlock[] = [];
  let paragraph: string[] = [];
  let listItems: string[] = [];
  let listOrdered = false;
  let codeLines: string[] | null = null;

  const flushParagraph = () => {
    if (paragraph.length) blocks.push({ type: 'paragraph', text: paragraph.join('\n') });
    paragraph = [];
  };
  const flushList = () => {
    if (listItems.length) blocks.push({ type: 'list', ordered: listOrdered, items: listItems });
    listItems = [];
  };

  for (const line of content.split(/\r?\n/)) {
    if (codeLines) {
      if (line.trimStart().startsWith('```')) {
        blocks.push({ type: 'code', text: codeLines.join('\n') });
        codeLines = null;
      } else {
        codeLines.push(line);
      }
      continue;
    }

    if (line.trimStart().startsWith('```')) {
      flushParagraph();
      flushList();
      codeLines = [];
      continue;
    }

    const heading = line.match(/^\s{0,3}(#{1,3})\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();
      blocks.push({ type: 'heading', level: heading[1].length, text: heading[2] });
      continue;
    }

    const listItem = line.match(/^\s*(?:(- |\* )|(\d+[.)]\s+))(.+)$/);
    if (listItem) {
      flushParagraph();
      const ordered = Boolean(listItem[2]);
      if (listItems.length && ordered !== listOrdered) flushList();
      if (!listItems.length) listOrdered = ordered;
      listItems.push(listItem[3]);
      continue;
    }

    const quote = line.match(/^\s*&gt;\s?(.*)$|^\s*>\s?(.*)$/);
    if (quote) {
      flushParagraph();
      flushList();
      blocks.push({ type: 'quote', text: quote[1] ?? quote[2] ?? '' });
      continue;
    }

    if (!line.trim()) {
      flushParagraph();
      flushList();
      continue;
    }
    flushList();
    paragraph.push(line);
  }

  flushParagraph();
  flushList();
  if (codeLines) blocks.push({ type: 'code', text: codeLines.join('\n') });

  return <div className="chat-markdown">
    {blocks.map((block, index) => {
      if (block.type === 'heading') {
        const Tag = `h${block.level}` as 'h1' | 'h2' | 'h3';
        return <Tag key={index}>{renderInlineMarkdown(block.text)}</Tag>;
      }
      if (block.type === 'list') {
        const Tag = block.ordered ? 'ol' : 'ul';
        return <Tag key={index}>{block.items.map((item, itemIndex) => <li key={itemIndex}>{renderInlineMarkdown(item)}</li>)}</Tag>;
      }
      if (block.type === 'quote') return <blockquote key={index}>{renderInlineMarkdown(block.text)}</blockquote>;
      if (block.type === 'code') return <pre key={index}><code>{block.text}</code></pre>;
      return <p key={index}>{renderInlineMarkdown(block.text)}</p>;
    })}
  </div>;
};

export const LegalChat: React.FC<LegalChatProps> = ({ language }) => {
  const isAr = language === 'ar';

  const thread = React.useRef<HTMLDivElement>(null);
  const session = React.useRef<string>();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  React.useEffect(() => {
    if (thread.current) thread.current.scrollTop = thread.current.scrollHeight;
  }, [messages]);
  const [inputQuestion, setInputQuestion] = useState('');
  const [loading, setLoading] = useState(false);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});

  const sampleSuggestions = isAr
    ? [
        'ما هي شروط الحضانة وموانعها في مدونة الأسرة؟',
        'كيف تتم مسطرة التطليق للشقاق وحقوق الزوجين؟',
        'ما هي شروط عقد الشغل غير محدد المدة (CDI)؟',
        'هل تسقط الحضانة بزواج الأم الحاضنة؟',
      ]
    : [
        'Quelles sont les conditions du divorce pour discorde (Chikak) ?',
        'Quels sont les motifs de déchéance du droit de garde selon la Moudawana ?',
        'Quelles sont les indemnités légales en cas de licenciement abusif ?',
        'Quels sont les effets de la clause résolutoire dans un bail commercial ?',
      ];

  const handleSend = async (questionText?: string) => {
    const q = (questionText || inputQuestion).trim();
    if (!q || loading) return;

    const userMsg: ChatMessage = {
      id: `usr_${Date.now()}`,
      sender: 'user',
      content: q,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setInputQuestion('');
    setLoading(true);

    try {
      const resp = await api.sendChatMessage(q, language, session.current);
      session.current = resp.session_id;
      const assistantMsg: ChatMessage = {
        id: `asst_${Date.now()}`,
        sender: 'assistant',
        content: resp.final_answer,
        sources: resp.sources,
        confidence: resp.confidence,
        incomplete: resp.status !== "completed",
        requires_human_review: resp.requires_human_review || resp.status !== "completed",
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        suggested_action: resp.suggested_action,
        suggested_action_label: resp.suggested_action_label,
      };
      setMessages((prev) => [...prev, assistantMsg]);
    } catch (err: unknown) {
      const errorMsg: ChatMessage = {
        id: `err_${Date.now()}`,
        incomplete: true,
        sender: 'assistant',
        content: err instanceof Error
          ? err.message
          : (isAr
            ? 'الخدمة القانونية غير متاحة مؤقتاً. يرجى إعادة المحاولة لاحقاً.'
            : 'Le service juridique est temporairement indisponible. Veuillez réessayer plus tard.'),
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setLoading(false);
    }
  };

  const toggleSource = (msgId: string) => {
    setExpandedSources((prev) => ({ ...prev, [msgId]: !prev[msgId] }));
  };

  return (
    <div className={messages.length ? "chat-shell" : "chat-shell chat-start"}>
      {/* Messages Window */}
      <div className="chat-thread" ref={thread} role="log" aria-live="polite">
        {!messages.length && <header className="chat-intro"><Scale size={32}/><h1>{isAr ? "كيف يمكنني مساعدتك؟" : "Quelle est votre question juridique ?"}</h1><p>{isAr ? "اطرح سؤالك بالعربية أو الفرنسية." : "Posez votre question en français ou en arabe."}</p></header>}
        {messages.map((msg) => {
          const isUser = msg.sender === 'user';
          return (
            <div
              key={msg.id}
              className={`animate-fade-in chat-row ${isUser ? 'chat-row--user' : 'chat-row--assistant'}`}
            >
              {/* Message Bubble */}
              <div className={`chat-bubble ${isUser ? 'chat-bubble--user' : 'chat-bubble--assistant'}`}>
                {!isUser && (
                  <div className="chat-meta">
                    <Scale size={15} aria-hidden="true" />
                    <span>AL-MOUSTACHAR</span>
                    {msg.confidence !== undefined && (
                      <span className="chat-confidence">
                        <CheckCircle size={12} aria-hidden="true" />
                        {(msg.confidence * 100).toFixed(0)}% {isAr ? 'ثقة' : 'confiance'}
                      </span>
                    )}
                  </div>
                )}
                <div className="chat-bubble__content" dir="auto">
                  {isUser ? msg.content : renderAssistantMarkdown(msg.content)}
                </div>

                {/* Sources Section */}
                {msg.incomplete && <p className="review-note">{isAr ? "تحليل غير مكتمل" : "Analyse incomplète"}</p>}
                {msg.requires_human_review && <p className="review-note">{isAr ? "تحتاج الإجابة إلى مراجعة قانونية" : "Revue humaine requise"}</p>}
                {msg.sources && msg.sources.length > 0 && (
                  <div className="chat-sources">
                    <button
                      type="button"
                      className="chat-sources__toggle"
                      onClick={() => toggleSource(msg.id)}
                      aria-expanded={Boolean(expandedSources[msg.id])}
                    >
                      <BookOpen size={14} aria-hidden="true" />
                      <span>
                        {isAr ? `المراجع المذكورة (${msg.sources.length})` : `Références citées (${msg.sources.length})`}
                      </span>
                      {expandedSources[msg.id] ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
                    </button>

                    {expandedSources[msg.id] && (
                      <div className="chat-sources__list">
                        {msg.sources.map((src, idx) => (
                          <div key={idx} className="chat-source">
                            <span className="chat-source__badge">[{idx + 1}]</span>
                            <span dir="auto">{src}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

              </div>
              <span style={{ fontSize: 10, color: 'var(--text-faint)', marginTop: 4, paddingInline: 4 }}>
                {msg.timestamp}
              </span>
            </div>
          );
        })}

        {loading && (
          <div className="chat-loading" role="status" aria-live="polite">
            <RefreshCw size={16} className="animate-spin" aria-hidden="true" />
            <span>
              {isAr ? 'جاري استخراج المواد وتطبيق القواعد القانونية...' : 'Consultation du corpus juridique en cours...'}
            </span>
          </div>
        )}
      </div>

      {/* Suggestion Chips */}
      {!messages.length && <div className="chat-suggestions">
        {sampleSuggestions.map((suggestion, idx) => (
          <button
            key={idx}
            type="button"
            className="chat-suggestion"
            onClick={() => handleSend(suggestion)}
          >
            <Sparkles size={12} color="var(--legal-gold)" aria-hidden="true" />
            <span>{suggestion}</span>
          </button>
        ))}
      </div>}

      {/* Input Bar */}
      <div className="chat-inputbar">
        <textarea
          value={inputQuestion}
          onChange={(e) => setInputQuestion(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault();
              handleSend();
            }
          }}
          placeholder={
            isAr
              ? 'اكتب سؤالك القانوني…'
              : 'Écrivez votre question juridique…'
          }
          aria-label={isAr ? 'سؤالك القانوني' : 'Votre question juridique'}
          rows={2}
        />
        <button
          type="button"
          className="chat-send"
          onClick={() => handleSend()}
          disabled={loading || !inputQuestion.trim()}
          aria-label={isAr ? 'إرسال السؤال' : 'Envoyer la question'}
          style={{
            backgroundColor: loading || !inputQuestion.trim() ? '#cbd5e1' : 'var(--primary-navy)',
            cursor: loading || !inputQuestion.trim() ? 'not-allowed' : 'pointer',
          }}
        >
          <Send size={18} className={isAr ? 'rtl-flip' : undefined} aria-hidden="true" />
        </button>
      </div>

      {/* Legal Disclaimer */}
      <div style={{
        marginTop: 10,
        textAlign: 'center',
        fontSize: 11,
        color: 'var(--text-muted)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: 6,
        flexWrap: 'wrap',
      }}>
        <AlertTriangle size={13} color="var(--legal-gold)" aria-hidden="true" />
        <span>
          {isAr
            ? 'تنبيه: يوفر المستشار توجيهاً وثائقياً مستنداً للنصوص الرسمية للمملكة المغربية ولا يُعوّض استشارة محامٍ أو عدل محلف.'
            : "AL-MOUSTACHAR fournit une orientation documentaire basée sur les textes officiels du Royaume du Maroc et ne remplace pas la consultation d'un avocat ou d'un adoul assermenté."}
        </span>
      </div>
    </div>
  );
};
