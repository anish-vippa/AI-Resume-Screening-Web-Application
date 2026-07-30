const form = document.querySelector('#screening-form');
const resumesInput = document.querySelector('#resumes');
const jobFileInput = document.querySelector('#job-file');
const dropzone = document.querySelector('#dropzone');
const selectedFiles = document.querySelector('#selected-files');
const resultsSection = document.querySelector('#results-section');
const candidateList = document.querySelector('#candidate-list');
const modal = document.querySelector('#candidate-modal');
let candidates = [];

function escapeHtml(value) { return String(value).replace(/[&<>'"]/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[char])); }
function showFiles(files) { selectedFiles.innerHTML = [...files].map(file => `<span class="file-chip">${escapeHtml(file.name)}</span>`).join(''); }
resumesInput.addEventListener('change', () => showFiles(resumesInput.files));
jobFileInput.addEventListener('change', () => document.querySelector('#job-file-name').textContent = jobFileInput.files[0]?.name || 'No file selected');
['dragenter', 'dragover'].forEach(event => dropzone.addEventListener(event, e => { e.preventDefault(); dropzone.classList.add('dragover'); }));
['dragleave', 'drop'].forEach(event => dropzone.addEventListener(event, e => { e.preventDefault(); dropzone.classList.remove('dragover'); }));
dropzone.addEventListener('drop', event => { resumesInput.files = event.dataTransfer.files; showFiles(resumesInput.files); });

form.addEventListener('submit', async event => {
  event.preventDefault();
  const error = document.querySelector('#form-error');
  error.textContent = '';
  if (!document.querySelector('#job-description').value.trim() && !jobFileInput.files.length) return error.textContent = 'Please paste or upload a job description.';
  if (!resumesInput.files.length) return error.textContent = 'Please select at least one resume.';
  const data = new FormData();
  data.append('job_description', document.querySelector('#job-description').value);
  if (jobFileInput.files[0]) data.append('job_file', jobFileInput.files[0]);
  [...resumesInput.files].forEach(file => data.append('resumes', file));
  document.querySelector('#loading').classList.remove('hidden');
  document.querySelector('#submit-button').disabled = true;
  try {
    const response = await fetch('/api/screen', { method: 'POST', body: data });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || 'Screening could not be completed.');
    candidates = result.candidates;
    document.querySelector('#result-summary').textContent = `${candidates.length} candidate${candidates.length === 1 ? '' : 's'} ranked against this role${result.job_skills.length ? ` | Key job skills: ${result.job_skills.join(', ')}` : ''}`;
    const warning = document.querySelector('#warning-box');
    warning.textContent = result.warnings?.length ? `Some files were skipped: ${result.warnings.join(' | ')}` : '';
    warning.classList.toggle('hidden', !result.warnings?.length);
    resultsSection.classList.remove('hidden'); renderCandidates(); resultsSection.scrollIntoView({ behavior: 'smooth' });
  } catch (err) { error.textContent = err.message; }
  finally { document.querySelector('#loading').classList.add('hidden'); document.querySelector('#submit-button').disabled = false; }
});

function renderCandidates() {
  const search = document.querySelector('#search-input').value.toLowerCase();
  const minimum = Number(document.querySelector('#score-filter').value);
  const shown = candidates.filter(candidate => candidate.score >= minimum && `${candidate.name} ${candidate.skills.join(' ')}`.toLowerCase().includes(search));
  candidateList.innerHTML = shown.length ? shown.map(candidate => `<article class="candidate-card"><div class="rank"><span>RANK</span>#${candidates.indexOf(candidate)+1}</div><div><h3 class="candidate-name">${escapeHtml(candidate.name)}</h3><p class="candidate-sub">${escapeHtml(candidate.filename)} | ${candidate.experience_years ? `${candidate.experience_years}+ years detected` : 'Experience not detected'}</p><div class="skill-tags">${candidate.skills.slice(0,6).map(skill => `<span class="skill-tag">${escapeHtml(skill)}</span>`).join('') || '<span class="skill-tag">No predefined skills detected</span>'}</div></div><div class="score"><strong>${candidate.score}%</strong><span>ATS relevance score</span><button class="details-button" data-id="${candidate.id}">View details</button></div></article>`).join('') : '<div class="empty-state"><strong>No candidates match these filters.</strong><span>Try lowering the score threshold or clear the search field.</span></div>';
  document.querySelectorAll('.details-button').forEach(button => button.addEventListener('click', () => openDetails(button.dataset.id)));
}
document.querySelector('#search-input').addEventListener('input', renderCandidates); document.querySelector('#score-filter').addEventListener('change', renderCandidates);
async function openDetails(id) { const response = await fetch(`/api/candidates/${id}`); const c = await response.json(); if (!response.ok) return alert(c.error || 'Candidate details could not be loaded. Please try again.'); document.querySelector('#modal-content').innerHTML = `<p class="eyebrow">Candidate profile</p><h2 class="modal-title">${escapeHtml(c.name)} <span style="color:#11885a">${c.score}%</span></h2><p class="muted">${escapeHtml(c.filename)} | ${c.experience_years || 'No'} years detected</p><div class="detail-grid"><div class="detail-box"><h3>Extracted skills</h3><ul>${list(c.skills)}</ul></div><div class="detail-box"><h3>Missing skills</h3><ul>${list(c.missing_skills)}</ul></div><div class="detail-box"><h3>Strengths</h3><ul>${list(c.strengths)}</ul></div><div class="detail-box"><h3>Areas to review</h3><ul>${list(c.weaknesses)}</ul></div></div><h3>Extracted resume text</h3><div class="resume-text">${escapeHtml(c.resume_text)}</div>`; modal.showModal(); }
function list(items) { return items.length ? items.map(item => `<li>${escapeHtml(item)}</li>`).join('') : '<li>None detected</li>'; }
document.querySelector('#close-modal').addEventListener('click', () => modal.close()); modal.addEventListener('click', e => { if (e.target === modal) modal.close(); });
document.querySelector('#new-screening').addEventListener('click', () => { resultsSection.classList.add('hidden'); form.reset(); selectedFiles.innerHTML = ''; window.scrollTo({ top: 0, behavior: 'smooth' }); });
document.querySelector('#export-csv').addEventListener('click', () => { const rows = [['Rank','Candidate','Score','Skills','Missing skills'], ...candidates.map((c,i) => [i+1,c.name,`${c.score}%`,c.skills.join('; '),c.missing_skills.join('; ')])]; const csv = rows.map(row => row.map(value => `"${String(value).replaceAll('"','""')}"`).join(',')).join('\n'); const link = document.createElement('a'); link.href = URL.createObjectURL(new Blob([csv], {type:'text/csv'})); link.download = 'talentmatch-results.csv'; link.click(); URL.revokeObjectURL(link.href); });
