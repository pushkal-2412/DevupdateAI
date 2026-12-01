/**
 * DevUpdate AI – Frontend JavaScript Logic
 * Communicates with FastAPI backend.
 * Never displays fake or hardcoded statistics.
 */

document.addEventListener("DOMContentLoaded", () => {
    initTabs();
    loadHealthStatus();
    loadDashboard();
    loadReleases();
    loadDigestHistory();
    loadMemory();
    loadEvaluationMetrics();
    initEventListeners();
});

let currentFilter = "all";
let latestDigestData = null;

/* -------------------------------------------------------------
 * Markdown / Text Cleaning Helper for Release Snippets
 * ------------------------------------------------------------- */
function formatReleaseSummary(content, maxChars = 200) {
    if (!content) return "No description provided in release notes.";

    let text = content;
    // 1. Remove code blocks
    text = text.replace(/```[\s\S]*?```/g, " ");
    // 2. Remove HTML tags if any remain
    text = text.replace(/<[^>]+>/g, " ");
    // 3. Remove Markdown images ![alt](url)
    text = text.replace(/!\[([^\]]*)\]\([^)]*\)/g, "");
    // 4. Convert Markdown links [text](url) to just text
    text = text.replace(/\[([^\]]+)\]\([^)]*\)/g, "$1");
    // 5. Remove raw URLs
    text = text.replace(/https?:\/\/\S+/g, "");
    // 6. Remove backslash escapes before brackets
    text = text.replace(/\\([\[\]()])/g, "$1");
    // 7. Remove commit hashes like [e0c71bcd1c]
    text = text.replace(/\[[a-f0-9]{7,12}\]/gi, "");
    // 8. Remove headings (#, ##, ###, etc.)
    text = text.replace(/^#{1,6}\s+/gm, "");
    // 9. Remove blockquotes
    text = text.replace(/^\s*>\s+/gm, "");
    // 10. Remove inline code ticks
    text = text.replace(/`([^`]+)`/g, "$1");
    // 11. Remove bold / italic / strikethrough markers (*, _, ~, **)
    text = text.replace(/[*_~]{1,3}(.*?)[*_~]{1,3}/g, "$1");
    // 12. Remove list markers (*, -, +, 1., etc.) at start of lines
    text = text.replace(/^[\s]*[-*+]\s+/gm, "");
    text = text.replace(/^[\s]*\d+\.\s+/gm, "");
    // 13. Remove common PR/author citations like 'by @user in #123' or '(#1234)'
    text = text.replace(/\bby\s+@[a-zA-Z0-9_-]+/gi, "");
    text = text.replace(/\bin\s+#\d+/gi, "");
    text = text.replace(/\(#\d+\)/g, "");
    text = text.replace(/#\d+\b/g, "");
    // 14. Remove horizontal rules and decorative lines
    text = text.replace(/^[-*=_]{2,}\s*$/gm, "");
    // 15. Remove remaining raw symbols like #, |, *, _, ~, `, >
    text = text.replace(/[#|*~`>]/g, " ");
    // 16. Collapse consecutive spaces and newlines
    text = text.replace(/\s+/g, " ").trim();
    // 17. Strip common redundant heading prefixes
    text = text.replace(/^(what's changed|notable changes|highlights|overview|release notes|changelog)[:\s-]*/gi, "").trim();

    if (!text) return "Official release notes available via inspect details.";

    if (text.length > maxChars) {
        let cut = text.slice(0, maxChars);
        const lastSpace = cut.lastIndexOf(" ");
        if (lastSpace > maxChars - 35) {
            cut = cut.slice(0, lastSpace);
        }
        return cut.trim() + "...";
    }
    return text;
}

/* -------------------------------------------------------------
 * Tab Navigation
 * ------------------------------------------------------------- */
function initTabs() {
    const navLinks = document.querySelectorAll(".nav-link");
    const tabPanes = document.querySelectorAll(".tab-pane");

    navLinks.forEach(link => {
        link.addEventListener("click", () => {
            const tabId = link.getAttribute("data-tab");
            navLinks.forEach(l => l.classList.remove("active"));
            tabPanes.forEach(p => p.classList.remove("active"));

            link.classList.add("active");
            const target = document.getElementById(tabId);
            if (target) target.classList.add("active");

            // Refresh tab-specific data on visit
            if (tabId === "tab-dashboard") loadDashboard();
            if (tabId === "tab-releases") loadReleases();
            if (tabId === "tab-memory") loadMemory();
            if (tabId === "tab-eval") loadEvaluationMetrics();
        });
    });

    const btnViewAll = document.getElementById("btn-view-all-releases");
    if (btnViewAll) {
        btnViewAll.addEventListener("click", () => {
            document.querySelector(".nav-link[data-tab='tab-releases']").click();
        });
    }
}

/* -------------------------------------------------------------
 * System Health & Status
 * ------------------------------------------------------------- */
async function loadHealthStatus() {
    try {
        const res = await fetch("/api/health");
        if (!res.ok) return;
        const data = await res.json();

        document.getElementById("status-firecrawl").textContent = data.firecrawl_status;
        document.getElementById("status-llm").textContent = data.llm_status;
        document.getElementById("status-memory").textContent = data.memory_status;

        const memoryActive = document.getElementById("memory-active-status");
        if (memoryActive) memoryActive.textContent = data.memory_status;
    } catch (e) {
        console.error("Health check error", e);
    }
}

/* -------------------------------------------------------------
 * Dashboard
 * ------------------------------------------------------------- */
async function loadDashboard() {
    try {
        const evalRes = await fetch("/api/evaluation");
        if (evalRes.ok) {
            const metrics = await evalRes.json();
            document.getElementById("dash-total-releases").textContent = metrics.total_releases_collected;
            document.getElementById("dash-high-priority").textContent = metrics.high_priority_count;
            document.getElementById("dash-security-count").textContent = metrics.security_releases_count;
            document.getElementById("dash-breaking-count").textContent = metrics.breaking_releases_count;
        }

        // Recent releases (top 5)
        const relRes = await fetch("/api/releases?limit=5");
        const listContainer = document.getElementById("dash-recent-list");

        if (relRes.ok) {
            const releases = await relRes.json();
            if (releases.length === 0) {
                listContainer.innerHTML = '<div class="empty-state">No releases collected yet. Fetch updates to get started.</div>';
                return;
            }

            listContainer.innerHTML = releases.map(r => `
                <div class="release-item">
                    <div class="release-top-row">
                        <div class="release-title-area">
                            <span class="release-software">${escapeHtml(r.software_name)}</span>
                            <span class="release-version">${escapeHtml(r.version)}</span>
                            ${r.release_date ? `<span class="release-date">${escapeHtml(r.release_date)}</span>` : ''}
                        </div>
                        <div class="release-flags">
                            ${r.has_security_updates ? '<span class="flag-badge flag-security">Security</span>' : ''}
                            ${r.has_breaking_changes ? '<span class="flag-badge flag-breaking">Breaking</span>' : ''}
                            ${r.is_reviewed ? '<span class="status-val text-xs">Reviewed</span>' : ''}
                        </div>
                    </div>
                    <div class="release-snippet">${escapeHtml(formatReleaseSummary(r.cleaned_content))}</div>
                    <div class="release-footer-row">
                        <a href="${escapeHtml(r.source_url)}" target="_blank" rel="noopener noreferrer" class="link-source">Official Release Source ↗</a>
                        <button class="btn btn-sm btn-outline" onclick="openReleaseModal(${r.id})">View Details</button>
                    </div>
                </div>
            `).join("");
        }
    } catch (e) {
        console.error("Dashboard load failed", e);
    }
}

/* -------------------------------------------------------------
 * Release Monitor
 * ------------------------------------------------------------- */
async function loadReleases() {
    const container = document.getElementById("releases-container");
    const searchVal = document.getElementById("release-search") ? document.getElementById("release-search").value : "";

    let url = `/api/releases?limit=100`;
    if (searchVal) url += `&search=${encodeURIComponent(searchVal)}`;
    if (currentFilter === "reviewed") url += `&is_reviewed=true`;
    if (currentFilter === "unreviewed") url += `&is_reviewed=false`;
    if (currentFilter === "security") url += `&has_security=true`;
    if (currentFilter === "breaking") url += `&has_breaking=true`;

    try {
        const res = await fetch(url);
        if (!res.ok) throw new Error("Could not fetch releases.");
        const releases = await res.json();

        if (releases.length === 0) {
            container.innerHTML = '<div class="empty-state">No releases collected yet. Fetch updates to get started.</div>';
            return;
        }

        container.innerHTML = releases.map(r => `
            <div class="release-item">
                <div class="release-top-row">
                    <div class="release-title-area">
                        <span class="release-software">${escapeHtml(r.software_name)}</span>
                        <span class="release-version">${escapeHtml(r.version)}</span>
                        ${r.release_date ? `<span class="release-date">${escapeHtml(r.release_date)}</span>` : ''}
                    </div>
                    <div class="release-flags">
                        ${r.has_security_updates ? '<span class="flag-badge flag-security">Security Update</span>' : ''}
                        ${r.has_breaking_changes ? '<span class="flag-badge flag-breaking">Breaking Change</span>' : ''}
                        <button class="btn btn-sm btn-outline" onclick="toggleReviewed(${r.id})">
                            ${r.is_reviewed ? '✓ Reviewed' : 'Mark Reviewed'}
                        </button>
                    </div>
                </div>
                <div class="release-snippet">${escapeHtml(formatReleaseSummary(r.cleaned_content))}</div>
                <div class="release-footer-row">
                    <a href="${escapeHtml(r.source_url)}" target="_blank" rel="noopener noreferrer" class="link-source">Official Source (${escapeHtml(r.collected_via)}) ↗</a>
                    <button class="btn btn-sm btn-outline" onclick="openReleaseModal(${r.id})">Inspect Full Content</button>
                </div>
            </div>
        `).join("");
    } catch (e) {
        container.innerHTML = `<div class="empty-state text-secondary">${e.message}</div>`;
    }
}

/* -------------------------------------------------------------
 * AI Digest
 * ------------------------------------------------------------- */
async function loadDigestHistory() {
    try {
        const res = await fetch("/api/digest/history?limit=1");
        if (res.ok) {
            const digests = await res.json();
            if (digests.length > 0) {
                renderDigest(digests[0]);
            }
        }
    } catch (e) {
        console.error("Digest history error", e);
    }
}

function renderDigest(data) {
    latestDigestData = data;
    const container = document.getElementById("digest-result-container");
    const evalBox = document.getElementById("digest-eval-box");
    const btnCopy = document.getElementById("btn-copy-digest");
    const btnDownload = document.getElementById("btn-download-digest");

    if (btnCopy) btnCopy.disabled = false;
    if (btnDownload) btnDownload.disabled = false;
    if (evalBox) evalBox.classList.remove("hidden");

    container.innerHTML = `
        <div class="digest-box">
            <div class="digest-header">
                <h3>${escapeHtml(data.title)}</h3>
                <div class="digest-meta">
                    <span>Generated: ${data.generated_at ? new Date(data.generated_at).toLocaleString() : 'Just now'}</span>
                    <span> • Execution Time: ${data.generation_time_sec}s</span>
                </div>
            </div>

            <div class="digest-section ai-highlight">
                <h4>Executive Summary</h4>
                <p>${escapeHtml(data.executive_summary)}</p>
            </div>

            ${data.important_updates && data.important_updates.length > 0 ? `
            <div class="digest-section">
                <h4>Important Updates</h4>
                <ul class="digest-list">
                    ${data.important_updates.map(item => `<li>${escapeHtml(item)}</li>`).join("")}
                </ul>
            </div>` : ''}

            ${data.security_updates && data.security_updates.length > 0 ? `
            <div class="digest-section">
                <h4>Security Updates</h4>
                <ul class="digest-list">
                    ${data.security_updates.map(item => `<li>${escapeHtml(item)}</li>`).join("")}
                </ul>
            </div>` : ''}

            ${data.breaking_changes && data.breaking_changes.length > 0 ? `
            <div class="digest-section">
                <h4>Breaking Changes</h4>
                <ul class="digest-list">
                    ${data.breaking_changes.map(item => `<li>${escapeHtml(item)}</li>`).join("")}
                </ul>
            </div>` : ''}

            <div class="digest-section">
                <h4>Developer Impact</h4>
                <p>${escapeHtml(data.developer_impact)}</p>
            </div>

            ${data.recommended_actions && data.recommended_actions.length > 0 ? `
            <div class="digest-section">
                <h4>Recommended Actions</h4>
                <ul class="digest-list">
                    ${data.recommended_actions.map(item => `<li>${escapeHtml(item)}</li>`).join("")}
                </ul>
            </div>` : ''}

            ${data.historical_context ? `
            <div class="digest-section">
                <h4>Historical Context & Team Preferences</h4>
                <p class="text-secondary">${escapeHtml(data.historical_context)}</p>
            </div>` : ''}
        </div>
    `;
}

/* -------------------------------------------------------------
 * Team Memory
 * ------------------------------------------------------------- */
async function loadMemory() {
    const container = document.getElementById("memory-items-list");
    try {
        const res = await fetch("/api/memory");
        if (!res.ok) throw new Error("Could not load memory.");
        const data = await res.json();

        if (data.items.length === 0) {
            container.innerHTML = '<div class="empty-state">No team memory items configured. Add your tech stack or project context to guide AI digests.</div>';
            return;
        }

        container.innerHTML = data.items.map(m => `
            <div class="memory-item-card">
                <div>
                    <div>
                        <span class="memory-item-key">${escapeHtml(m.key)}</span>
                        <span class="memory-item-cat">${escapeHtml(m.category)}</span>
                    </div>
                    <div class="memory-item-val">${escapeHtml(m.value)}</div>
                </div>
                <button class="btn btn-sm btn-outline" onclick="deleteMemory(${m.id})">Delete</button>
            </div>
        `).join("");
    } catch (e) {
        container.innerHTML = `<div class="empty-state text-secondary">${e.message}</div>`;
    }
}

/* -------------------------------------------------------------
 * Evaluation Metrics
 * ------------------------------------------------------------- */
async function loadEvaluationMetrics() {
    try {
        const res = await fetch("/api/evaluation");
        if (!res.ok) return;
        const data = await res.json();

        const elCollected = document.getElementById("eval-total-collected");
        const elAnalyzed = document.getElementById("eval-total-analyzed");
        const elDigests = document.getElementById("eval-digests-generated");
        const elAvgTime = document.getElementById("eval-avg-time");

        if (elCollected) elCollected.textContent = data.total_releases_collected;
        if (elAnalyzed) elAnalyzed.textContent = data.total_releases_analyzed;
        if (elDigests) elDigests.textContent = data.total_digests_generated;
        if (elAvgTime) elAvgTime.textContent = data.avg_generation_time_seconds ? `${data.avg_generation_time_seconds}s` : "N/A";

        const container = document.getElementById("eval-ratings-container");
        if (container) {
            if (!data.feedback_count || data.feedback_count === 0) {
                container.innerHTML = '<div class="empty-state">No evaluation feedback submitted yet.</div>';
            } else {
                container.innerHTML = `
                    <div class="ratings-summary-grid">
                        <div class="rating-box">
                            <span class="rating-label">Accuracy</span>
                            <span class="rating-value">${data.avg_accuracy_rating ? data.avg_accuracy_rating + '/5' : 'N/A'}</span>
                        </div>
                        <div class="rating-box">
                            <span class="rating-label">Relevance</span>
                            <span class="rating-value">${data.avg_relevance_rating ? data.avg_relevance_rating + '/5' : 'N/A'}</span>
                        </div>
                        <div class="rating-box">
                            <span class="rating-label">Clarity</span>
                            <span class="rating-value">${data.avg_clarity_rating ? data.avg_clarity_rating + '/5' : 'N/A'}</span>
                        </div>
                        <div class="rating-box">
                            <span class="rating-label">Usefulness</span>
                            <span class="rating-value">${data.avg_usefulness_rating ? data.avg_usefulness_rating + '/5' : 'N/A'}</span>
                        </div>
                    </div>
                    <p class="text-secondary text-xs mt-3">Total User Submissions: <strong>${data.feedback_count}</strong></p>
                `;
            }
        }
    } catch (e) {
        console.error("Evaluation load failed", e);
    }
}

/* -------------------------------------------------------------
 * Event Listeners & Actions
 * ------------------------------------------------------------- */
function initEventListeners() {
    // Fetch Updates Buttons
    const fetchHandler = async () => {
        const fetchBtns = [
            document.getElementById("btn-dash-fetch"),
            document.getElementById("btn-monitor-fetch")
        ].filter(Boolean);

        fetchBtns.forEach(btn => {
            btn.disabled = true;
            btn.dataset.origText = btn.textContent;
            btn.textContent = "Fetching updates...";
        });

        showAlert("Connecting to official repositories and fetching latest releases...", "warning");

        try {
            const res = await fetch("/api/releases/fetch", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ source_type: "official" })
            });
            const data = await res.json();
            if (!res.ok) {
                showAlert(data.detail || "Collection failed", "error");
                return;
            }

            if (data.collected_new > 0) {
                showAlert(`Collection complete: ${data.collected_new} new official release(s) added, ${data.duplicates_skipped} duplicates skipped.`, "success");
            } else {
                showAlert(`All releases up to date: ${data.duplicates_skipped} official release(s) verified in database, 0 new.`, "success");
            }

            loadDashboard();
            loadReleases();
            loadEvaluationMetrics();
        } catch (e) {
            showAlert("Fetch error: " + e.message, "error");
        } finally {
            fetchBtns.forEach(btn => {
                btn.disabled = false;
                if (btn.dataset.origText) {
                    btn.textContent = btn.dataset.origText;
                }
            });
        }
    };

    const btnDashFetch = document.getElementById("btn-dash-fetch");
    const btnMonFetch = document.getElementById("btn-monitor-fetch");
    if (btnDashFetch) btnDashFetch.addEventListener("click", fetchHandler);
    if (btnMonFetch) btnMonFetch.addEventListener("click", fetchHandler);

    // Generate Digest Button
    const digestHandler = async () => {
        const digestBtns = [
            document.getElementById("btn-dash-digest"),
            document.getElementById("btn-generate-digest")
        ].filter(Boolean);

        digestBtns.forEach(btn => {
            btn.disabled = true;
            btn.dataset.origText = btn.textContent;
            btn.textContent = "Synthesizing...";
        });

        showAlert("Generating AI Digest from actual collected releases...", "warning");
        try {
            const res = await fetch("/api/digest/generate", { method: "POST" });
            const data = await res.json();
            if (!res.ok) {
                showAlert(data.detail || "Digest generation failed.", "error");
                return;
            }
            showAlert("AI Digest successfully synthesized!", "success");
            renderDigest(data);
            loadEvaluationMetrics();
            document.querySelector(".nav-link[data-tab='tab-digest']").click();
        } catch (e) {
            showAlert("Error: " + e.message, "error");
        } finally {
            digestBtns.forEach(btn => {
                btn.disabled = false;
                if (btn.dataset.origText) {
                    btn.textContent = btn.dataset.origText;
                }
            });
        }
    };

    const btnDashDigest = document.getElementById("btn-dash-digest");
    const btnGenDigest = document.getElementById("btn-generate-digest");
    if (btnDashDigest) btnDashDigest.addEventListener("click", digestHandler);
    if (btnGenDigest) btnGenDigest.addEventListener("click", digestHandler);

    // Filter Pills
    const filterPills = document.querySelectorAll(".filter-pill");
    filterPills.forEach(pill => {
        pill.addEventListener("click", () => {
            filterPills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            currentFilter = pill.getAttribute("data-filter");
            loadReleases();
        });
    });

    // Search Input
    const searchInput = document.getElementById("release-search");
    if (searchInput) {
        searchInput.addEventListener("input", debounce(() => {
            loadReleases();
        }, 300));
    }

    // Add Memory Form
    const formMem = document.getElementById("form-add-memory");
    if (formMem) {
        formMem.addEventListener("submit", async (e) => {
            e.preventDefault();
            const payload = {
                category: document.getElementById("mem-category").value,
                key: document.getElementById("mem-key").value,
                value: document.getElementById("mem-value").value
            };
            try {
                const res = await fetch("/api/memory", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                if (!res.ok) throw new Error("Failed to save memory.");
                showAlert("Team memory item saved.", "success");
                formMem.reset();
                loadMemory();
            } catch (err) {
                showAlert(err.message, "error");
            }
        });
    }

    // Evaluation Feedback Form
    const formEval = document.getElementById("form-evaluate-digest");
    if (formEval) {
        formEval.addEventListener("submit", async (e) => {
            e.preventDefault();
            const payload = {
                digest_id: latestDigestData ? latestDigestData.id : null,
                accuracy_rating: parseInt(document.getElementById("eval-accuracy").value),
                relevance_rating: parseInt(document.getElementById("eval-relevance").value),
                clarity_rating: parseInt(document.getElementById("eval-clarity").value),
                usefulness_rating: parseInt(document.getElementById("eval-usefulness").value),
                comments: document.getElementById("eval-comments").value || null
            };
            try {
                const res = await fetch("/api/evaluation/submit", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(payload)
                });
                if (!res.ok) throw new Error("Failed to submit feedback.");
                showAlert("Feedback submitted! Real evaluation metrics updated.", "success");
                formEval.reset();
                loadEvaluationMetrics();
            } catch (err) {
                showAlert(err.message, "error");
            }
        });
    }

    // Copy Digest
    const btnCopy = document.getElementById("btn-copy-digest");
    if (btnCopy) {
        btnCopy.addEventListener("click", () => {
            if (!latestDigestData) return;
            const md = formatDigestToMarkdown(latestDigestData);
            navigator.clipboard.writeText(md);
            showAlert("Digest copied to clipboard as Markdown!", "success");
        });
    }

    // Download Digest
    const btnDownload = document.getElementById("btn-download-digest");
    if (btnDownload) {
        btnDownload.addEventListener("click", () => {
            if (!latestDigestData) return;
            const md = formatDigestToMarkdown(latestDigestData);
            const blob = new Blob([md], { type: "text/markdown" });
            const a = document.createElement("a");
            a.href = URL.createObjectURL(blob);
            a.download = `DevUpdate-Digest-${new Date().toISOString().slice(0, 10)}.md`;
            a.click();
        });
    }

    // Close Modal
    const btnCloseModal = document.getElementById("btn-close-modal");
    const modalBackdrop = document.getElementById("modal-release-detail");
    if (btnCloseModal && modalBackdrop) {
        btnCloseModal.addEventListener("click", () => modalBackdrop.classList.remove("active"));
        modalBackdrop.addEventListener("click", (e) => {
            if (e.target === modalBackdrop) modalBackdrop.classList.remove("active");
        });
    }
}

/* -------------------------------------------------------------
 * Global Functions
 * ------------------------------------------------------------- */
window.toggleReviewed = async (id) => {
    try {
        const res = await fetch(`/api/releases/${id}/review`, { method: "POST" });
        if (res.ok) {
            loadReleases();
            loadDashboard();
        }
    } catch (e) {
        console.error(e);
    }
};

window.deleteMemory = async (id) => {
    if (!confirm("Delete this memory item?")) return;
    try {
        const res = await fetch(`/api/memory/${id}`, { method: "DELETE" });
        if (res.ok) {
            loadMemory();
        }
    } catch (e) {
        console.error(e);
    }
};

window.openReleaseModal = async (id) => {
    const modal = document.getElementById("modal-release-detail");
    const title = document.getElementById("modal-title");
    const body = document.getElementById("modal-body-content");

    try {
        const res = await fetch(`/api/releases/${id}`);
        if (!res.ok) return;
        const r = await res.json();

        title.textContent = `${r.software_name} ${r.version}`;
        body.innerHTML = `
            <div style="margin-bottom: 12px;">
                <strong>Source:</strong> <a href="${escapeHtml(r.source_url)}" target="_blank" rel="noopener noreferrer" class="link-source">${escapeHtml(r.source_url)} ↗</a><br>
                <strong>Collected Date:</strong> ${r.collected_at ? new Date(r.collected_at).toLocaleDateString() : 'N/A'}<br>
                <strong>Official Published Date:</strong> ${escapeHtml(r.release_date || 'Not specified')}<br>
                <strong>Security Fixes Mentioned:</strong> ${r.has_security_updates ? 'Yes' : 'No'}<br>
                <strong>Breaking Changes Mentioned:</strong> ${r.has_breaking_changes ? 'Yes' : 'No'}
            </div>
            <h4 style="margin: 12px 0 6px;">Cleaned Content (Used by AI):</h4>
            <pre style="background: #F7F7F8; padding: 10px; border-radius: 4px; max-height: 200px; overflow-y: auto; font-family: monospace; font-size: 11px;">${escapeHtml(r.cleaned_content)}</pre>
            <h4 style="margin: 12px 0 6px;">Original Raw Content (Preserved for Verification):</h4>
            <pre style="background: #F7F7F8; padding: 10px; border-radius: 4px; max-height: 200px; overflow-y: auto; font-family: monospace; font-size: 11px;">${escapeHtml(r.raw_content)}</pre>
        `;
        modal.classList.add("active");
    } catch (e) {
        console.error(e);
    }
};

function formatDigestToMarkdown(d) {
    let lines = [
        `# ${d.title}`,
        `*Generated on ${d.generated_at} via DevUpdate AI*`,
        ``,
        `## Executive Summary`,
        d.executive_summary,
        ``
    ];

    if (d.important_updates && d.important_updates.length) {
        lines.push(`## Important Updates`);
        d.important_updates.forEach(u => lines.push(`- ${u}`));
        lines.push(``);
    }

    if (d.security_updates && d.security_updates.length) {
        lines.push(`## Security Updates`);
        d.security_updates.forEach(s => lines.push(`- ${s}`));
        lines.push(``);
    }

    if (d.breaking_changes && d.breaking_changes.length) {
        lines.push(`## Breaking Changes`);
        d.breaking_changes.forEach(b => lines.push(`- ${b}`));
        lines.push(``);
    }

    lines.push(`## Developer Impact`);
    lines.push(d.developer_impact);
    lines.push(``);

    if (d.recommended_actions && d.recommended_actions.length) {
        lines.push(`## Recommended Actions`);
        d.recommended_actions.forEach(a => lines.push(`- [ ] ${a}`));
        lines.push(``);
    }

    if (d.historical_context) {
        lines.push(`## Historical Context`);
        lines.push(d.historical_context);
    }

    return lines.join("\n");
}

function showAlert(msg, type = "success") {
    const el = document.getElementById("global-alert");
    if (!el) return;
    el.className = `alert alert-${type}`;
    el.textContent = msg;
    el.classList.remove("hidden");
    setTimeout(() => {
        el.classList.add("hidden");
    }, 4500);
}

function debounce(func, wait) {
    let timeout;
    return function (...args) {
        clearTimeout(timeout);
        timeout = setTimeout(() => func.apply(this, args), wait);
    };
}

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}
