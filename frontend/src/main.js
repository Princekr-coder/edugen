import {
  createIcons,
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BarChart3,
  CheckCircle,
  ChevronLeft,
  Download,
  FileDown,
  FileText,
  GraduationCap,
  HelpCircle,
  Map as MapIcon,
  MessageSquare,
  Paperclip,
  Play,
  Presentation,
  RefreshCw,
  RotateCcw,
  Send,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide';
import { animate, stagger, inView } from 'motion';

const icons = {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BarChart3,
  CheckCircle,
  ChevronLeft,
  Download,
  FileDown,
  FileText,
  GraduationCap,
  HelpCircle,
  Map: MapIcon,
  MessageSquare,
  Paperclip,
  Play,
  Presentation,
  RefreshCw,
  RotateCcw,
  Send,
  Sparkles,
  Trash2,
  UploadCloud,
};

createIcons({ icons });

// DOM References
const hero = document.getElementById('hero');
const howItWorks = document.getElementById('how-it-works');
const features = document.getElementById('features');
const appArea = document.getElementById('app-area');
const btnBack = document.getElementById('btn-back');
const appTitle = document.getElementById('app-title');
const appForm = document.getElementById('app-form');
const appResult = document.getElementById('app-result');
const loadingState = document.getElementById('loading-state');
const loadingMessage = document.getElementById('loading-message');
const resultContent = document.getElementById('result-content');
const resultHeading = document.getElementById('result-heading');
const resultSubtext = document.getElementById('result-subtext');
const resultData = document.getElementById('result-data');
const resultActions = document.getElementById('result-actions');
const errorState = document.getElementById('error-state');
const errorMessage = document.getElementById('error-message');
const btnNewGen = document.getElementById('btn-new-gen');
const btnRetry = document.getElementById('btn-retry');
const btnDownload = document.getElementById('btn-download');
const featureCards = document.querySelectorAll('.feature-card');
const toolChips = document.querySelectorAll('.tool-chip');
const apiStatusPill = document.getElementById('api-status-pill');
const apiStatusText = document.getElementById('api-status-text');
const chatFab = document.getElementById('chat-fab');

const EXAM_OPTIONS = [
  'JEE Main',
  'NEET',
  'Class 12th CBSE Physics',
  'Class 12th CBSE Chemistry',
  'Class 10th CBSE Science',
  'GATE CSE',
  'UPSC Prelims',
  'CAT',
  'Bank PO Prelims',
  'Custom',
];

let currentToolKey = null;
let currentMode = null;
let selectedFiles = [];
let activeBlobUrl = null;
let chatMessages = [];
let chatSending = false;

// --- Utility Functions ---
function escapeHtml(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function getExamSelectHtml(id = 'exam-select') {
  return EXAM_OPTIONS.map((name) => {
    const label = name === 'Custom' ? 'Custom (Upload your own PDF/DOCX)' : name;
    return `<option value="${escapeHtml(name)}">${escapeHtml(label)}</option>`;
  }).join('');
}

function getTomorrowIsoDate(daysOffset = 30) {
  const dt = new Date();
  dt.setDate(dt.getDate() + daysOffset);
  return dt.toISOString().split('T')[0];
}

function getMinTomorrowDate() {
  return getTomorrowIsoDate(1);
}

function extractFilenameFromHeader(headerValue, fallback) {
  if (!headerValue) return fallback;
  const match = /filename\*?=(?:UTF-8'')?["']?([^"';]+)["']?/i.exec(headerValue);
  return match && match[1] ? decodeURIComponent(match[1].trim()) : fallback;
}

function revokeActiveBlob() {
  if (activeBlobUrl) {
    window.URL.revokeObjectURL(activeBlobUrl);
    activeBlobUrl = null;
  }
}

function triggerDownload(url, filename) {
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function fileUploadHtml(label = 'Reference Documents (Optional for presets, Required for Custom)', required = false) {
  return `
    <div class="form-group" id="file-upload-group">
      <label class="form-label">${escapeHtml(label)}</label>
      <div class="file-drop-area" id="file-drop">
        <i data-lucide="upload-cloud"></i>
        <p class="file-drop-text">Click to browse or drag &amp; drop PDF, DOCX, or TXT files here</p>
        <input type="file" name="files" multiple accept=".pdf,.doc,.docx,.txt,.md" style="display: none;" id="file-input" ${required ? 'data-required="true"' : ''} />
      </div>
      <div class="file-list" id="file-list"></div>
    </div>
  `;
}

// --- Animations & Status Check ---
animate('#hero-badge', { opacity: [0, 1], y: [16, 0] }, { duration: 0.5 });
animate('#hero-title', { opacity: [0, 1], y: [24, 0] }, { duration: 0.7, delay: 0.08 });
animate('#hero-subtitle', { opacity: [0, 1], y: [24, 0] }, { duration: 0.7, delay: 0.16 });
animate('#hero-actions', { opacity: [0, 1], y: [24, 0] }, { duration: 0.7, delay: 0.24 });
animate('#hero-visual', { opacity: [0, 1], scale: [0.97, 1] }, { duration: 0.9, delay: 0.3 });

inView('.features-section', () => {
  animate('.feature-card', { opacity: [0, 1], y: [30, 0] }, { duration: 0.5, delay: stagger(0.08) });
});

async function checkApiHealth() {
  try {
    const res = await fetch('/api/health');
    if (!res.ok) throw new Error('Offline');
    const data = await res.json();
    if (data.ai_configured) {
      apiStatusPill.className = 'status-pill ok';
      apiStatusText.textContent = 'AI Ready';
    } else {
      apiStatusPill.className = 'status-pill warn';
      apiStatusText.textContent = 'API Key Missing';
    }
  } catch {
    apiStatusPill.className = 'status-pill err';
    apiStatusText.textContent = 'Backend Offline';
  }
}
checkApiHealth();

// --- Tool Definitions ---
const tools = {
  quiz: {
    title: 'Smart Quiz Generator',
    modes: [
      { id: 'exam', label: 'Exam & PYQ Weighted' },
      { id: 'manual', label: 'Topic / Chapter Drill' },
      { id: 'document', label: 'From Uploaded PDF/DOCX' },
    ],
    defaultMode: 'exam',
    renderForm(mode) {
      if (mode === 'manual') {
        return `
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">Class / Grade</label>
              <input type="text" name="class" class="form-control" placeholder="e.g. Class 12" required />
            </div>
            <div class="form-group">
              <label class="form-label">Subject / Course</label>
              <input type="text" name="course" class="form-control" placeholder="e.g. Physics" required />
            </div>
          </div>
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">Chapter</label>
              <input type="text" name="chapter" class="form-control" placeholder="e.g. Electrostatics" required />
            </div>
            <div class="form-group">
              <label class="form-label">Specific Topic (Optional)</label>
              <input type="text" name="topic" class="form-control" placeholder="e.g. Gauss's Law" />
            </div>
          </div>
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">Number of Questions</label>
              <input type="number" name="num_questions" class="form-control" value="5" min="1" max="25" required />
            </div>
            <div class="form-group">
              <label class="form-label">Difficulty</label>
              <select name="difficulty" class="form-control">
                <option value="easy">Easy</option>
                <option value="medium" selected>Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" data-alt-action="quiz-manual-docx">
              <i data-lucide="file-down"></i> Download DOCX
            </button>
            <button type="button" class="btn btn-secondary" data-alt-action="quiz-manual-ppt">
              <i data-lucide="presentation"></i> Download PPTX
            </button>
            <button type="submit" class="btn btn-primary">
              <i data-lucide="play"></i> Start Interactive Quiz
            </button>
          </div>
        `;
      }
      if (mode === 'document') {
        return `
          ${fileUploadHtml('Upload Study Material (PDF, DOCX, or TXT)', true)}
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">Number of Questions</label>
              <input type="number" name="num_mcqs" class="form-control" value="8" min="1" max="25" required />
            </div>
            <div class="form-group">
              <label class="form-label">Difficulty</label>
              <select name="difficulty" class="form-control">
                <option value="easy">Easy</option>
                <option value="medium" selected>Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
            <div class="form-group">
              <label class="form-label">Language</label>
              <input type="text" name="language" class="form-control" value="English" required />
            </div>
          </div>
          <div class="form-actions">
            <button type="button" class="btn btn-secondary" data-alt-action="quiz-doc-docx">
              <i data-lucide="file-down"></i> Download as DOCX
            </button>
            <button type="submit" class="btn btn-primary">
              <i data-lucide="play"></i> Start Interactive Quiz
            </button>
          </div>
        `;
      }
      return `
        <input type="hidden" name="generate_quiz" value="true" />
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Exam</label>
            <select name="exam" class="form-control" required>${getExamSelectHtml()}</select>
          </div>
          <div class="form-group">
            <label class="form-label">Subject</label>
            <input type="text" name="subject" class="form-control" placeholder="e.g. Physics" value="Physics" required />
          </div>
        </div>
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Number of Questions</label>
            <input type="number" name="num_quiz" class="form-control" value="10" min="1" max="25" required />
          </div>
          <div class="form-group">
            <label class="form-label">Difficulty</label>
            <select name="quiz_difficulty" class="form-control">
              <option value="easy">Easy</option>
              <option value="medium" selected>Medium</option>
              <option value="hard">Hard</option>
            </select>
          </div>
          <div class="form-group">
            <label class="form-label">Language</label>
            <input type="text" name="language" class="form-control" value="English" required />
          </div>
        </div>
        ${fileUploadHtml('Custom / Extra Reference Docs (Required for Custom exam)', false)}
        <div class="form-actions">
          <button type="submit" class="btn btn-primary">
            <i data-lucide="play"></i> Generate Interactive Quiz
          </button>
        </div>
      `;
    },
  },

  paper: {
    title: 'Mock Question Paper Generator',
    modes: [],
    renderForm() {
      return `
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Exam Blueprint</label>
            <select name="exam" class="form-control" required>${getExamSelectHtml()}</select>
          </div>
          <div class="form-group">
            <label class="form-label">Subject Focus (Optional)</label>
            <input type="text" name="subject" class="form-control" placeholder="e.g. All subjects or Organic Chemistry" />
          </div>
        </div>
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Paper Length</label>
            <select name="mode" class="form-control">
              <option value="quick" selected>Quick Practice Paper (Fast, ~15–25 Qs)</option>
              <option value="full">Full Official Exam Pattern (30–180 Qs)</option>
            </select>
            <p class="form-hint">Quick mode is ideal for rapid practice; Full mode follows the complete official section counts.</p>
          </div>
          <div class="form-group">
            <label class="form-label">Language</label>
            <input type="text" name="language" class="form-control" value="English" required />
          </div>
        </div>
        <div class="form-group">
          <label class="checkbox-row">
            <input type="checkbox" name="include_answers" value="true" checked />
            Include Answer Key at the end of each section
          </label>
        </div>
        ${fileUploadHtml('Reference Syllabus / Past Papers (Required for Custom exam)', false)}
        <div class="form-actions">
          <button type="submit" class="btn btn-primary">
            <i data-lucide="file-text"></i> Generate Question Paper (.docx)
          </button>
        </div>
      `;
    },
  },

  roadmap: {
    title: 'Personalized Study Roadmap',
    modes: [],
    renderForm() {
      return `
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Exam</label>
            <select name="exam" class="form-control" required>${getExamSelectHtml()}</select>
          </div>
          <div class="form-group">
            <label class="form-label">Subject</label>
            <input type="text" name="subject" class="form-control" placeholder="e.g. Physics &amp; Chemistry" value="Physics" required />
          </div>
        </div>
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Target Exam Date</label>
            <input type="date" name="exam_date" class="form-control" min="${getMinTomorrowDate()}" value="${getTomorrowIsoDate(45)}" required />
          </div>
          <div class="form-group">
            <label class="form-label">Daily Study Hours</label>
            <input type="number" name="daily_hours" class="form-control" value="4" min="1" max="16" required />
          </div>
          <div class="form-group">
            <label class="form-label">Language</label>
            <input type="text" name="language" class="form-control" value="English" required />
          </div>
        </div>
        ${fileUploadHtml('Custom Syllabus / Notes (Required for Custom exam)', false)}
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" data-alt-action="roadmap-docx">
            <i data-lucide="file-down"></i> Export DOCX
          </button>
          <button type="button" class="btn btn-secondary" data-alt-action="roadmap-pdf">
            <i data-lucide="file-down"></i> Export PDF
          </button>
          <button type="submit" class="btn btn-primary">
            <i data-lucide="map"></i> View Interactive Roadmap
          </button>
        </div>
      `;
    },
  },

  weightage: {
    title: 'Syllabus & Weightage Analyzer',
    modes: [],
    renderForm() {
      return `
        <input type="hidden" name="generate_quiz" value="false" />
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Exam</label>
            <select name="exam" class="form-control" required>${getExamSelectHtml()}</select>
          </div>
          <div class="form-group">
            <label class="form-label">Subject</label>
            <input type="text" name="subject" class="form-control" placeholder="e.g. Physics" value="Physics" required />
          </div>
          <div class="form-group">
            <label class="form-label">Language</label>
            <input type="text" name="language" class="form-control" value="English" required />
          </div>
        </div>
        ${fileUploadHtml('Custom Syllabus / Past Papers (Required for Custom exam)', false)}
        <div class="form-actions">
          <button type="button" class="btn btn-secondary" data-alt-action="weightage-pdf">
            <i data-lucide="file-down"></i> Download PDF Report
          </button>
          <button type="submit" class="btn btn-primary">
            <i data-lucide="bar-chart-3"></i> Analyze Weightage
          </button>
        </div>
      `;
    },
  },

  slides: {
    title: 'AI Slide Deck Studio',
    modes: [
      { id: 'manual', label: 'From Topic & Syllabus' },
      { id: 'pdf', label: 'From Uploaded PDF / Notes' },
    ],
    defaultMode: 'manual',
    renderForm(mode) {
      if (mode === 'pdf') {
        return `
          ${fileUploadHtml('Upload Study Document (PDF, DOCX, or TXT)', true)}
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">Presentation Topic / Title</label>
              <input type="text" name="topic" class="form-control" placeholder="e.g. Electromagnetic Induction Summary" required />
            </div>
            <div class="form-group">
              <label class="form-label">Number of Slides</label>
              <input type="number" name="slides_num" class="form-control" value="6" min="2" max="15" required />
            </div>
          </div>
          <div class="form-actions">
            <button type="submit" class="btn btn-primary">
              <i data-lucide="presentation"></i> Generate PowerPoint (.pptx)
            </button>
          </div>
        `;
      }
      return `
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Grade / Level</label>
            <input type="text" name="grade" class="form-control" placeholder="e.g. Class 12" value="Class 12" required />
          </div>
          <div class="form-group">
            <label class="form-label">Subject</label>
            <input type="text" name="subject" class="form-control" placeholder="e.g. Physics" required />
          </div>
        </div>
        <div class="form-grid">
          <div class="form-group">
            <label class="form-label">Chapter</label>
            <input type="text" name="chapter" class="form-control" placeholder="e.g. Optics" required />
          </div>
          <div class="form-group">
            <label class="form-label">Specific Topic</label>
            <input type="text" name="topic" class="form-control" placeholder="e.g. Wave Optics &amp; Interference" required />
          </div>
          <div class="form-group">
            <label class="form-label">Number of Slides</label>
            <input type="number" name="slides_num" class="form-control" value="6" min="2" max="15" required />
          </div>
        </div>
        <div class="form-actions">
          <button type="submit" class="btn btn-primary">
            <i data-lucide="presentation"></i> Generate PowerPoint (.pptx)
          </button>
        </div>
      `;
    },
  },

  chat: {
    title: 'AI Study Tutor Chatbot',
    modes: [],
    renderForm() {
      const examOptions = ['General', ...EXAM_OPTIONS.filter((e) => e !== 'Custom')]
        .map((name) => {
          const label = name === 'General' ? 'General Academics' : name;
          return `<option value="${escapeHtml(name)}">${escapeHtml(label)}</option>`;
        })
        .join('');

      return `
        <div class="chat-shell">
          <div class="chat-context-bar">
            <div class="form-group">
              <label class="form-label">Exam / Syllabus Context</label>
              <select id="chat-exam" class="form-control">${examOptions}</select>
            </div>
            <div class="form-group">
              <label class="form-label">Subject (Optional)</label>
              <input type="text" id="chat-subject" class="form-control" placeholder="e.g. Physics, Organic Chem" />
            </div>
            <div class="form-group">
              <label class="form-label">Tutor Style</label>
              <select id="chat-mode" class="form-control">
                <option value="tutor" selected>Step-by-Step Tutor</option>
                <option value="concise">Quick Revision Notes</option>
                <option value="socratic">Hint-Guided (Socratic)</option>
              </select>
            </div>
          </div>

          <div class="chat-messages" id="chat-messages"></div>

          <div class="chat-toolbar-row">
            <div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">
              <button type="button" class="btn btn-secondary" id="chat-attach-btn">
                <i data-lucide="paperclip"></i> Attach PDF / Notes
              </button>
              <input type="file" id="chat-file-input" multiple accept=".pdf,.doc,.docx,.txt,.md" style="display:none;" />
              <div class="file-list" id="file-list" style="margin-top:0;"></div>
            </div>
            <button type="button" class="btn btn-secondary" id="chat-clear-btn">
              <i data-lucide="trash-2"></i> Clear Chat
            </button>
          </div>

          <div class="chat-input-row">
            <textarea
              id="chat-input"
              class="form-control"
              rows="2"
              placeholder="Ask any question, paste a problem, or ask about your attached notes... (Enter to send, Shift+Enter for new line)"
            ></textarea>
            <button type="button" class="btn btn-primary" id="chat-send-btn">
              <i data-lucide="send"></i> Send
            </button>
          </div>
        </div>
      `;
    },
  },
};

// --- Navigation & View Switching ---
function scrollToSection(id) {
  document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' });
}

document.getElementById('nav-cta')?.addEventListener('click', () => scrollToSection('features'));
document.getElementById('btn-explore')?.addEventListener('click', () => scrollToSection('features'));
document.getElementById('btn-generate')?.addEventListener('click', () => openTool('quiz'));
document.getElementById('btn-hero-chat')?.addEventListener('click', () => openTool('chat'));
document.getElementById('nav-tutor-btn')?.addEventListener('click', () => openTool('chat'));
chatFab?.addEventListener('click', () => openTool('chat'));
document.getElementById('nav-logo')?.addEventListener('click', (e) => {
  e.preventDefault();
  closeWorkspace();
});

document.querySelectorAll('.nav-links a').forEach((link) => {
  link.addEventListener('click', (e) => {
    const href = link.getAttribute('href');
    if (href?.startsWith('#')) {
      e.preventDefault();
      if (appArea.style.display !== 'none') {
        closeWorkspace(() => scrollToSection(href.slice(1)));
      } else {
        scrollToSection(href.slice(1));
      }
    }
  });
});

function closeWorkspace(callback) {
  revokeActiveBlob();
  appArea.style.display = 'none';
  hero.style.display = 'flex';
  howItWorks.style.display = 'block';
  features.style.display = 'block';
  if (chatFab) chatFab.style.display = 'inline-flex';
  if (typeof callback === 'function') callback();
}

btnBack?.addEventListener('click', () => closeWorkspace());
btnNewGen?.addEventListener('click', showFormView);
btnRetry?.addEventListener('click', showFormView);

function showFormView() {
  appResult.style.display = 'none';
  appForm.style.display = 'block';
}

function renderFileList() {
  const listEl = document.getElementById('file-list');
  if (!listEl) return;
  if (!selectedFiles.length) {
    listEl.innerHTML = '';
    return;
  }
  listEl.innerHTML = selectedFiles
    .map(
      (f, idx) => `
      <span class="file-chip">
        <span>${escapeHtml(f.name)} (${Math.max(1, Math.round(f.size / 1024))} KB)</span>
        <button type="button" data-remove-file="${idx}" style="border:none;background:none;cursor:pointer;color:#6B7280;font-weight:bold;" title="Remove">&times;</button>
      </span>
    `
    )
    .join('');

  listEl.querySelectorAll('[data-remove-file]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const idx = Number(btn.getAttribute('data-remove-file'));
      selectedFiles.splice(idx, 1);
      renderFileList();
    });
  });
}

function wireDynamicFormEvents() {
  createIcons({ icons });

  const fileDrop = document.getElementById('file-drop');
  const fileInput = document.getElementById('file-input');

  if (fileDrop && fileInput) {
    fileDrop.addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', (e) => {
      if (e.target.files?.length) {
        selectedFiles = [...selectedFiles, ...Array.from(e.target.files)];
        renderFileList();
      }
    });
    fileDrop.addEventListener('dragover', (e) => {
      e.preventDefault();
      fileDrop.classList.add('dragover');
    });
    fileDrop.addEventListener('dragleave', () => {
      fileDrop.classList.remove('dragover');
    });
    fileDrop.addEventListener('drop', (e) => {
      e.preventDefault();
      fileDrop.classList.remove('dragover');
      if (e.dataTransfer?.files?.length) {
        selectedFiles = [...selectedFiles, ...Array.from(e.dataTransfer.files)];
        renderFileList();
      }
    });
  }

  // Mode tabs inside form
  appForm.querySelectorAll('.mode-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      currentMode = tab.getAttribute('data-mode');
      renderCurrentToolForm();
    });
  });

  // Secondary action buttons (e.g. Export DOCX/PDF)
  appForm.querySelectorAll('[data-alt-action]').forEach((btn) => {
    btn.addEventListener('click', () => {
      if (!appForm.reportValidity()) return;
      const action = btn.getAttribute('data-alt-action');
      handleSubmission(action);
    });
  });
}

function formatAssistantMarkdown(rawText) {
  const escaped = escapeHtml(rawText);
  const lines = escaped.split(/\r?\n/);
  const out = [];
  let inList = false;

  const formatInline = (txt) =>
    txt
      .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
      .replace(/(^|[^*])\*([^*\n]+)\*(?!\*)/g, '$1<em>$2</em>')
      .replace(/`([^`]+)`/g, '<code>$1</code>');

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) {
      if (inList) {
        out.push('</ul>');
        inList = false;
      }
      continue;
    }

    if (/^[-*_]{3,}$/.test(line)) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push('<hr style="border:none;border-top:1px solid var(--border-color);margin:0.6rem 0;" />');
    } else if (/^#{3,6}\s+/.test(line)) {
      if (inList) { out.push('</ul>'); inList = false; }
      out.push(`<h5>${formatInline(line.replace(/^#{3,6}\s+/, ''))}</h5>`);
    } else if (/^#{1,2}\s+/.test(line)) {
      if (inList) { out.push('</ul>'); inList = false; }
      const heading = line.replace(/^#{1,2}\s+/, '');
      out.push(`<h4>${formatInline(heading)}</h4>`);
    } else if (/^[-*•]\s+/.test(line)) {
      if (!inList) {
        out.push('<ul>');
        inList = true;
      }
      out.push(`<li>${formatInline(line.replace(/^[-*•]\s+/, ''))}</li>`);
    } else {
      if (inList) {
        out.push('</ul>');
        inList = false;
      }
      out.push(`<p style="margin-bottom:0.4rem;">${formatInline(line)}</p>`);
    }
  }
  if (inList) out.push('</ul>');
  return out.join('');
}

function renderChatMessages() {
  const container = document.getElementById('chat-messages');
  if (!container) return;

  if (!chatMessages.length && !chatSending) {
    container.innerHTML = `
      <div class="chat-empty">
        <h4>Ask EduGen AI Tutor anything</h4>
        <p>Select an exam syllabus above or attach your own PDF/DOCX notes to get grounded explanations, derivations, and numerical walkthroughs.</p>
        <div class="starter-prompts">
          <button type="button" class="starter-btn" data-starter="Explain Gauss's Law and solve one numerical example step-by-step.">Explain Gauss's Law + example</button>
          <button type="button" class="starter-btn" data-starter="List the top 5 high-yield formulas in Rotational Motion with when to apply each.">Top Rotational Motion formulas</button>
          <button type="button" class="starter-btn" data-starter="Give me a quick 5-minute revision summary of Young's Double Slit Experiment.">Revise YDSE in 5 mins</button>
        </div>
      </div>
    `;
    container.querySelectorAll('[data-starter]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const inputEl = document.getElementById('chat-input');
        if (inputEl) {
          inputEl.value = btn.getAttribute('data-starter') || '';
          sendChatMessage();
        }
      });
    });
    return;
  }

  let html = chatMessages
    .map((msg) => {
      if (msg.role === 'user') {
        return `
          <div class="chat-bubble-row user">
            <span class="chat-role-label">You</span>
            <div class="chat-bubble user">${escapeHtml(msg.content).replace(/\n/g, '<br>')}</div>
          </div>
        `;
      }
      if (msg.error) {
        return `
          <div class="chat-bubble-row assistant">
            <span class="chat-role-label">EduGen Tutor</span>
            <div class="chat-bubble assistant error">${escapeHtml(msg.content)}</div>
          </div>
        `;
      }
      return `
        <div class="chat-bubble-row assistant">
          <span class="chat-role-label">EduGen Tutor${msg.sourcesUsed ? ' • Grounded in Reference Material' : ''}</span>
          <div class="chat-bubble assistant">${formatAssistantMarkdown(msg.content)}</div>
        </div>
      `;
    })
    .join('');

  if (chatSending) {
    html += `
      <div class="chat-bubble-row assistant">
        <span class="chat-role-label">EduGen Tutor</span>
        <div class="chat-bubble assistant">
          <div class="typing-dots"><span></span><span></span><span></span></div>
        </div>
      </div>
    `;
  }

  container.innerHTML = html;
  container.scrollTop = container.scrollHeight;
}

async function sendChatMessage() {
  if (chatSending) return;
  const inputEl = document.getElementById('chat-input');
  const sendBtn = document.getElementById('chat-send-btn');
  if (!inputEl) return;

  const text = inputEl.value.trim();
  if (!text) return;

  const exam = document.getElementById('chat-exam')?.value || 'General';
  const subject = document.getElementById('chat-subject')?.value || '';
  const mode = document.getElementById('chat-mode')?.value || 'tutor';

  // Build history from valid prior turns before appending the current message
  const historyPayload = chatMessages
    .filter((m) => !m.error)
    .slice(-12)
    .map((m) => ({ role: m.role, content: m.content }));

  chatMessages.push({ role: 'user', content: text });
  inputEl.value = '';
  chatSending = true;
  if (sendBtn) sendBtn.disabled = true;
  renderChatMessages();

  try {
    const fd = new FormData();
    fd.append('message', text);
    fd.append('exam', exam);
    fd.append('subject', subject);
    fd.append('mode', mode);
    fd.append('history', JSON.stringify(historyPayload));
    selectedFiles.forEach((file, idx) => {
      fd.append(idx === 0 ? 'files' : `files_${idx}`, file, file.name);
    });

    const response = await fetch('/api/chat/ask', { method: 'POST', body: fd });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.error || `Chat request failed (${response.status})`);
    }
    chatMessages.push({
      role: 'assistant',
      content: data.reply || '',
      sourcesUsed: Boolean(data.sources_used),
    });
  } catch (err) {
    chatMessages.push({
      role: 'assistant',
      content: err.message || 'Could not reach the AI tutor. Please try again.',
      error: true,
    });
  } finally {
    chatSending = false;
    if (sendBtn) sendBtn.disabled = false;
    renderChatMessages();
    inputEl.focus();
  }
}

function wireChatEvents() {
  renderChatMessages();
  renderFileList();

  const attachBtn = document.getElementById('chat-attach-btn');
  const chatFileInput = document.getElementById('chat-file-input');
  const clearBtn = document.getElementById('chat-clear-btn');
  const sendBtn = document.getElementById('chat-send-btn');
  const inputEl = document.getElementById('chat-input');

  attachBtn?.addEventListener('click', () => chatFileInput?.click());
  chatFileInput?.addEventListener('change', (e) => {
    if (e.target.files?.length) {
      selectedFiles = [...selectedFiles, ...Array.from(e.target.files)];
      renderFileList();
    }
    e.target.value = '';
  });

  clearBtn?.addEventListener('click', () => {
    chatMessages = [];
    selectedFiles = [];
    renderFileList();
    renderChatMessages();
  });

  sendBtn?.addEventListener('click', sendChatMessage);
  inputEl?.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendChatMessage();
    }
  });
}

function renderCurrentToolForm() {
  const tool = tools[currentToolKey];
  if (!tool) return;
  selectedFiles = [];
  appTitle.textContent = tool.title;

  let modeTabsHtml = '';
  if (tool.modes?.length) {
    modeTabsHtml = `<div class="mode-tabs">` +
      tool.modes
        .map(
          (m) =>
            `<button type="button" class="mode-tab ${m.id === currentMode ? 'active' : ''}" data-mode="${m.id}">${escapeHtml(m.label)}</button>`
        )
        .join('') +
      `</div>`;
  }

  appForm.innerHTML = modeTabsHtml + tool.renderForm(currentMode);
  showFormView();
  wireDynamicFormEvents();
  if (currentToolKey === 'chat') {
    wireChatEvents();
  }
}

function openTool(toolKey) {
  const tool = tools[toolKey];
  if (!tool) return;
  currentToolKey = toolKey;
  currentMode = tool.defaultMode || null;

  toolChips.forEach((chip) => {
    chip.classList.toggle('active', chip.getAttribute('data-tool') === toolKey);
  });
  if (chatFab) {
    chatFab.style.display = toolKey === 'chat' ? 'none' : 'inline-flex';
  }

  hero.style.display = 'none';
  howItWorks.style.display = 'none';
  features.style.display = 'none';
  appArea.style.display = 'block';

  renderCurrentToolForm();
  window.scrollTo({ top: 0, behavior: 'smooth' });
}

featureCards.forEach((card) => {
  card.addEventListener('click', () => openTool(card.getAttribute('data-feature')));
});

toolChips.forEach((chip) => {
  chip.addEventListener('click', () => openTool(chip.getAttribute('data-tool')));
});

// --- Result Renderers ---
function renderQuizResult(data) {
  const questions = Array.isArray(data.questions) ? data.questions : [];
  if (!questions.length) {
    resultData.innerHTML = `<p>No questions returned. Please try again.</p>`;
    return;
  }

  const state = { answered: 0, correct: 0, total: questions.length };
  const labels = ['A', 'B', 'C', 'D'];

  const renderScoreboard = () => {
    const scoreEl = document.getElementById('quiz-score-text');
    if (scoreEl) {
      scoreEl.textContent = `Score: ${state.correct} / ${state.total} (${state.answered} answered)`;
    }
  };

  let html = `
    <div class="quiz-scoreboard">
      <div>
        <strong id="quiz-score-text">Score: 0 / ${state.total} (0 answered)</strong>
      </div>
      <button type="button" class="btn btn-secondary" id="btn-retake-quiz">
        <i data-lucide="refresh-cw"></i> Reset Quiz
      </button>
    </div>
  `;

  questions.forEach((q, idx) => {
    const ansRaw = String(q.answer || '').trim();
    html += `
      <div class="quiz-card" data-q-index="${idx}">
        <div class="quiz-question">
          <span style="color: var(--accent-primary);">Q${idx + 1}.</span> ${escapeHtml(q.question)}
        </div>
        <div class="quiz-options">
          ${(q.options || [])
            .map((opt, optIdx) => {
              const letter = labels[optIdx] || String(optIdx + 1);
              const isCorrect =
                ansRaw.toUpperCase() === letter ||
                ansRaw.toUpperCase() === `${letter}.` ||
                ansRaw.toUpperCase() === `${letter})` ||
                ansRaw.toLowerCase() === String(opt).trim().toLowerCase();
              return `
                <button type="button" class="quiz-option" data-correct="${isCorrect}">
                  <strong>${letter}.</strong>
                  <span>${escapeHtml(opt)}</span>
                </button>
              `;
            })
            .join('')}
        </div>
        ${
          q.explanation
            ? `<div class="quiz-explanation" style="display: none;"><strong>Explanation:</strong> ${escapeHtml(q.explanation)}</div>`
            : ''
        }
      </div>
    `;
  });

  resultData.innerHTML = html;
  createIcons({ icons });

  resultData.querySelectorAll('.quiz-card').forEach((card) => {
    const opts = card.querySelectorAll('.quiz-option');
    const exp = card.querySelector('.quiz-explanation');
    opts.forEach((btn) => {
      btn.addEventListener('click', () => {
        if (card.dataset.locked === 'true') return;
        card.dataset.locked = 'true';
        state.answered += 1;
        const chosenCorrect = btn.dataset.correct === 'true';
        if (chosenCorrect) {
          state.correct += 1;
          btn.classList.add('correct');
        } else {
          btn.classList.add('wrong');
          opts.forEach((o) => {
            if (o.dataset.correct === 'true') o.classList.add('correct');
          });
        }
        opts.forEach((o) => {
          o.disabled = true;
        });
        if (exp) exp.style.display = 'block';
        renderScoreboard();
      });
    });
  });

  document.getElementById('btn-retake-quiz')?.addEventListener('click', () => renderQuizResult(data));
}

function renderRoadmapResult(data) {
  const topics = Array.isArray(data.high_priority_topics) ? data.high_priority_topics : [];
  const phases = Array.isArray(data.phases) ? data.phases : [];
  const tips = Array.isArray(data.weekly_tips) ? data.weekly_tips : [];

  let html = '';
  if (data.strategy_summary) {
    html += `
      <div class="summary-banner">
        <strong>Strategy (${escapeHtml(data.days_until_exam ?? '')} Days Remaining):</strong>
        <p style="margin-top:0.35rem;">${escapeHtml(data.strategy_summary)}</p>
      </div>
    `;
  }

  if (topics.length) {
    html += `<h4>High-Priority Topics</h4><div class="tag-list">` +
      topics.map((t) => `<span class="tag-pill">${escapeHtml(t)}</span>`).join('') +
      `</div>`;
  }

  phases.forEach((phase) => {
    const focus = Array.isArray(phase.focus_areas) ? phase.focus_areas : [];
    const tasks = Array.isArray(phase.daily_tasks) ? phase.daily_tasks : [];
    html += `
      <div class="phase-card">
        <div class="phase-header">
          <h4>${escapeHtml(phase.phase_name || 'Study Phase')}</h4>
          <span class="tag-pill">${escapeHtml(phase.days_range || '')}</span>
        </div>
        ${
          focus.length
            ? `<p style="font-size:0.85rem;color:var(--text-secondary);margin-bottom:0.5rem;"><strong>Focus:</strong> ${focus.map(escapeHtml).join(', ')}</p>`
            : ''
        }
        ${
          tasks.length
            ? `<ul style="padding-left:1.2rem;margin-bottom:0.65rem;">${tasks.map((t) => `<li style="margin-bottom:0.25rem;">${escapeHtml(t)}</li>`).join('')}</ul>`
            : ''
        }
        ${
          phase.milestone
            ? `<p style="font-size:0.85rem;color:var(--accent-primary);"><strong>Milestone:</strong> ${escapeHtml(phase.milestone)}</p>`
            : ''
        }
      </div>
    `;
  });

  if (tips.length) {
    html += `<div class="phase-card"><h4>Weekly Success Tips</h4><ul style="padding-left:1.2rem;margin-top:0.5rem;">` +
      tips.map((t) => `<li>${escapeHtml(t)}</li>`).join('') +
      `</ul></div>`;
  }

  resultData.innerHTML = html || `<pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre>`;
}

function renderWeightageResult(data) {
  let html = '';
  if (data.summary) {
    html += `<div class="summary-banner"><strong>Trend Summary:</strong><p style="margin-top:0.3rem;">${escapeHtml(data.summary)}</p></div>`;
  }

  const qTypes = data.question_type_breakdown || {};
  const qEntries = Object.entries(qTypes);
  if (qEntries.length) {
    html += `<div class="chapter-card"><h4 style="margin-bottom:0.9rem;">Question Type Distribution</h4>`;
    qEntries.forEach(([key, val]) => {
      const pct = Math.max(0, Math.min(100, Number(val) || 0));
      const label = key.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
      html += `
        <div class="bar-row">
          <div class="bar-label-row">
            <span>${escapeHtml(label)}</span>
            <strong>${pct}%</strong>
          </div>
          <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
        </div>
      `;
    });
    html += `</div>`;
  }

  const chapters = Array.isArray(data.chapter_breakdown) ? data.chapter_breakdown : [];
  chapters.forEach((chapterObj) => {
    Object.entries(chapterObj).forEach(([chapterName, topics]) => {
      html += `<div class="chapter-card"><h4 style="margin-bottom:0.85rem;">${escapeHtml(chapterName)}</h4>`;
      (Array.isArray(topics) ? topics : []).forEach((topic) => {
        const w = String(topic.weightage || 'Medium').toLowerCase();
        const badgeCls = w.includes('high') ? 'badge-high' : w.includes('low') ? 'badge-low' : 'badge-medium';
        html += `
          <div style="padding:0.65rem 0;border-top:1px solid var(--border-color);">
            <div class="phase-header" style="margin-bottom:0.3rem;">
              <strong>${escapeHtml(topic.topic)}</strong>
              <div style="display:flex;gap:0.5rem;align-items:center;">
                <span class="badge-pill ${badgeCls}">${escapeHtml(topic.weightage || 'Medium')}</span>
                ${topic.percentage !== undefined ? `<strong>${escapeHtml(topic.percentage)}%</strong>` : ''}
              </div>
            </div>
            ${
              Array.isArray(topic.subtopics) && topic.subtopics.length
                ? `<div class="tag-list" style="margin:0.35rem 0 0;">` +
                  topic.subtopics
                    .map((s) => `<span class="tag-pill">${escapeHtml(s.subtopic)}: ${escapeHtml(s.percentage)}%</span>`)
                    .join('') +
                  `</div>`
                : ''
            }
          </div>
        `;
      });
      html += `</div>`;
    });
  });

  resultData.innerHTML = html || `<pre>${escapeHtml(JSON.stringify(data, null, 2))}</pre>`;
}

// --- Submission Handler ---
function buildFormDataWithSelectedFiles(formEl) {
  const fd = new FormData(formEl);
  const answersCb = formEl.querySelector('input[name="include_answers"]');
  if (answersCb) {
    fd.set('include_answers', answersCb.checked ? 'true' : 'false');
  }
  fd.delete('files');
  selectedFiles.forEach((file, idx) => {
    fd.append(idx === 0 ? 'files' : `files_${idx}`, file, file.name);
  });
  return fd;
}

async function handleSubmission(altAction = null) {
  const formData = buildFormDataWithSelectedFiles(appForm);
  const examVal = formData.get('exam');

  // Client-side validation for Custom / Document upload modes
  const needsFiles =
    examVal === 'Custom' ||
    (currentToolKey === 'quiz' && currentMode === 'document') ||
    (currentToolKey === 'slides' && currentMode === 'pdf');

  if (needsFiles && selectedFiles.length === 0) {
    appForm.style.display = 'none';
    appResult.style.display = 'block';
    loadingState.style.display = 'none';
    resultContent.style.display = 'none';
    errorState.style.display = 'block';
    errorMessage.textContent = 'Please select or drop at least one PDF, DOCX, or TXT file first.';
    return;
  }

  let endpoint = '';
  let loadingMsg = 'Analyzing materials and generating output...';
  let fallbackExt = '.docx';

  if (altAction === 'quiz-manual-docx') {
    endpoint = '/api/quiz/generate_mcqs_manual_docx';
    loadingMsg = 'Generating formatted Word quiz...';
    fallbackExt = '.docx';
  } else if (altAction === 'quiz-manual-ppt') {
    endpoint = '/api/quiz/generate_mcqs_manual_ppt';
    loadingMsg = 'Building PowerPoint quiz deck...';
    fallbackExt = '.pptx';
  } else if (altAction === 'quiz-doc-docx') {
    endpoint = '/api/quiz/generate_mcqs_document_docx';
    loadingMsg = 'Extracting document and generating Word quiz...';
    fallbackExt = '.docx';
  } else if (altAction === 'roadmap-docx') {
    endpoint = '/api/roadmap/roadmap_gen_docx';
    loadingMsg = 'Building Word study roadmap...';
    fallbackExt = '.docx';
  } else if (altAction === 'roadmap-pdf') {
    endpoint = '/api/roadmap/roadmap_gen_pdf';
    loadingMsg = 'Building PDF study roadmap...';
    fallbackExt = '.pdf';
  } else if (altAction === 'weightage-pdf') {
    endpoint = '/api/weightage/weightage_analysis_pdf';
    loadingMsg = 'Generating Weightage Analysis PDF report...';
    fallbackExt = '.pdf';
  } else if (currentToolKey === 'quiz') {
    if (currentMode === 'manual') endpoint = '/api/quiz/generate_mcqs_manual_json';
    else if (currentMode === 'document') endpoint = '/api/quiz/generate_mcqs_document_json';
    else endpoint = '/api/weightage/weightage_analysis_json';
    loadingMsg = 'Crafting interactive quiz questions...';
  } else if (currentToolKey === 'paper') {
    endpoint = '/api/paper/generate_paper';
    loadingMsg = 'Assembling exam-accurate question paper (.docx)...';
    fallbackExt = '.docx';
  } else if (currentToolKey === 'roadmap') {
    endpoint = '/api/roadmap/roadmap_gen_json';
    loadingMsg = 'Planning your phased study roadmap...';
  } else if (currentToolKey === 'weightage') {
    endpoint = '/api/weightage/weightage_analysis_json';
    loadingMsg = 'Analyzing syllabus and past paper weightage...';
  } else if (currentToolKey === 'slides') {
    if (currentMode === 'pdf') {
      endpoint = '/api/ppt_pdf/generate_pdf_slides';
      loadingMsg = 'Summarizing document into PowerPoint slides...';
    } else {
      endpoint = '/api/ppt_manual/generate_manual_slides';
      loadingMsg = 'Designing PowerPoint presentation deck...';
    }
    fallbackExt = '.pptx';
  }

  revokeActiveBlob();
  btnDownload.style.display = 'none';
  appForm.style.display = 'none';
  appResult.style.display = 'block';
  loadingState.style.display = 'block';
  loadingMessage.textContent = loadingMsg;
  resultContent.style.display = 'none';
  errorState.style.display = 'none';

  try {
    const response = await fetch(endpoint, { method: 'POST', body: formData });
    const contentType = response.headers.get('content-type') || '';

    if (!response.ok) {
      let errMsg = `Request failed (${response.status})`;
      if (contentType.includes('application/json')) {
        const errBody = await response.json();
        errMsg = errBody.error || errMsg;
      }
      throw new Error(errMsg);
    }

    if (contentType.includes('application/json')) {
      const data = await response.json();
      if (currentToolKey === 'quiz' && data.questions) {
        resultHeading.textContent = 'Interactive Quiz Ready';
        resultSubtext.textContent = 'Select an option on each card to check your answer and explanation.';
        renderQuizResult(data);
      } else if (currentToolKey === 'roadmap') {
        resultHeading.textContent = 'Study Roadmap Ready';
        resultSubtext.textContent = `${data.exam || ''} — ${data.subject || ''}`;
        renderRoadmapResult(data);
      } else if (currentToolKey === 'weightage') {
        resultHeading.textContent = 'Weightage Analysis Complete';
        resultSubtext.textContent = `${data.exam || ''} — ${data.subject || ''}`;
        renderWeightageResult(data);
      } else {
        resultHeading.textContent = 'Generation Complete';
        resultSubtext.textContent = 'Structured JSON output';
        resultData.innerHTML = `<pre style="overflow-x:auto;"><code>${escapeHtml(JSON.stringify(data, null, 2))}</code></pre>`;
      }
    } else {
      const blob = await response.blob();
      activeBlobUrl = window.URL.createObjectURL(blob);
      const disp = response.headers.get('content-disposition');
      const filename = extractFilenameFromHeader(disp, `EduGen_Output${fallbackExt}`);

      btnDownload.style.display = 'inline-flex';
      btnDownload.onclick = () => triggerDownload(activeBlobUrl, filename);

      resultHeading.textContent = 'File Generated';
      resultSubtext.textContent = filename;

      if (contentType.includes('pdf')) {
        resultData.innerHTML = `<iframe src="${activeBlobUrl}" width="100%" height="560px" style="border:1px solid var(--border-color);border-radius:8px;"></iframe>`;
      } else {
        resultData.innerHTML = `
          <div class="summary-banner" style="margin-bottom:0;">
            <strong>Ready to Download:</strong> ${escapeHtml(filename)} (${Math.max(1, Math.round(blob.size / 1024))} KB).
            Click <strong>Download File</strong> above to save it.
          </div>
        `;
      }
    }

    loadingState.style.display = 'none';
    resultContent.style.display = 'block';
    createIcons({ icons });
  } catch (err) {
    loadingState.style.display = 'none';
    errorState.style.display = 'block';
    errorMessage.textContent = err.message || 'An error occurred during generation.';
    createIcons({ icons });
  }
}

appForm?.addEventListener('submit', (e) => {
  e.preventDefault();
  if (currentToolKey === 'chat') return;
  handleSubmission(null);
});
