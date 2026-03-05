   // 通用JavaScript函数

// 显示消息提示
function showMessage(message, type = 'info', duration = 3000) {
    // 创建消息元素
    const messageEl = document.createElement('div');
    messageEl.className = `message ${type}`;
    messageEl.innerHTML = `
        <i class="fas ${getMessageIcon(type)}"></i> 
        <span>${message}</span>
    `;
    
    // 添加到页面
    document.body.appendChild(messageEl);
    
    // 设置样式
    Object.assign(messageEl.style, {
        position: 'fixed',
        top: '20px',
        right: '20px',
        zIndex: '9999',
        minWidth: '300px',
        maxWidth: '500px',
        opacity: '0',
        transform: 'translateX(100%)',
        transition: 'all 0.3s ease'
    });
    
    // 显示动画
    setTimeout(() => {
        messageEl.style.opacity = '1';
        messageEl.style.transform = 'translateX(0)';
    }, 10);
    
    // 自动隐藏
    setTimeout(() => {
        messageEl.style.opacity = '0';
        messageEl.style.transform = 'translateX(100%)';
        setTimeout(() => {
            if (messageEl.parentNode) {
                messageEl.parentNode.removeChild(messageEl);
            }
        }, 300);
    }, duration);
}

// 获取消息图标
function getMessageIcon(type) {
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-exclamation-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    return icons[type] || 'fa-info-circle';
}

// 格式化数字
function formatNumber(num) {
    if (num >= 10000) {
        return (num / 10000).toFixed(1) + '万';
    }
    return num.toLocaleString();
}

// 格式化日期
function formatDate(dateStr) {
    if (!dateStr) return '-';
    
    const date = new Date(dateStr);
    const now = new Date();
    const diff = now - date;
    const days = Math.floor(diff / (1000 * 60 * 60 * 24));
    
    if (days === 0) return '今天';
    if (days === 1) return '昨天';
    if (days < 7) return `${days}天前`;
    if (days < 30) return `${Math.floor(days / 7)}周前`;
    if (days < 365) return `${Math.floor(days / 30)}月前`;
    return `${Math.floor(days / 365)}年前`;
}

// 格式化时间
function formatTime(timeStr) {
    if (!timeStr) return '-';
    
    const date = new Date(timeStr);
    const now = new Date();
    const diff = now - date;
    const minutes = Math.floor(diff / (1000 * 60));
    
    if (minutes < 1) return '刚刚';
    if (minutes < 60) return `${minutes}分钟前`;
    if (minutes < 1440) return `${Math.floor(minutes / 60)}小时前`;
    return `${Math.floor(minutes / 1440)}天前`;
}

// 防抖函数
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

// 节流函数
function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    }
}

// 复制到剪贴板
async function copyToClipboard(text) {
    try {
        await navigator.clipboard.writeText(text);
        showMessage('已复制到剪贴板', 'success');
        return true;
    } catch (err) {
        console.error('复制失败:', err);
        showMessage('复制失败', 'error');
        return false;
    }
}

// 下载文件
function downloadFile(url, filename) {
    const link = document.createElement('a');
    link.href = url;
    link.download = filename || '';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// 确认对话框
function confirmDialog(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// 加载状态管理
class LoadingManager {
    constructor() {
        this.loadingElements = new Map();
    }
    
    show(elementId, message = '加载中...') {
        const element = document.getElementById(elementId);
        if (!element) return;
        
        const loadingEl = document.createElement('div');
        loadingEl.className = 'loading-overlay';
        loadingEl.innerHTML = `
            <div class="loading-spinner">
                <i class="fas fa-spinner fa-spin"></i>
                <p>${message}</p>
            </div>
        `;
        
        element.style.position = 'relative';
        element.appendChild(loadingEl);
        this.loadingElements.set(elementId, loadingEl);
    }
    
    hide(elementId) {
        const loadingEl = this.loadingElements.get(elementId);
        if (loadingEl && loadingEl.parentNode) {
            loadingEl.parentNode.removeChild(loadingEl);
            this.loadingElements.delete(elementId);
        }
    }
}

// 全局加载管理器实例
const loadingManager = new LoadingManager();

// API请求封装
class ApiClient {
    constructor(baseURL = '') {
        this.baseURL = baseURL;
    }
    
    async request(url, options = {}) {
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        };
        
        try {
            const response = await fetch(this.baseURL + url, config);
            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.error || `HTTP ${response.status}`);
            }
            
            return data;
        } catch (error) {
            console.error('API请求失败:', error);
            throw error;
        }
    }
    
    async get(url, params = {}) {
        const searchParams = new URLSearchParams(params);
        const queryString = searchParams.toString();
        const fullUrl = queryString ? `${url}?${queryString}` : url;
        
        return this.request(fullUrl);
    }
    
    async post(url, data = {}) {
        return this.request(url, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }
    
    async put(url, data = {}) {
        return this.request(url, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }
    
    async delete(url) {
        return this.request(url, {
            method: 'DELETE'
        });
    }
}

// 全局API客户端实例
const api = new ApiClient();

// 表单验证
class FormValidator {
    constructor(formElement) {
        this.form = formElement;
        this.rules = {};
        this.messages = {};
    }
    
    addRule(fieldName, rule, message) {
        if (!this.rules[fieldName]) {
            this.rules[fieldName] = [];
        }
        this.rules[fieldName].push(rule);
        
        if (!this.messages[fieldName]) {
            this.messages[fieldName] = [];
        }
        this.messages[fieldName].push(message);
    }
    
    validate() {
        let isValid = true;
        const errors = {};
        
        for (const [fieldName, rules] of Object.entries(this.rules)) {
            const field = this.form.querySelector(`[name="${fieldName}"]`);
            if (!field) continue;
            
            const value = field.value.trim();
            
            for (let i = 0; i < rules.length; i++) {
                const rule = rules[i];
                const message = this.messages[fieldName][i];
                
                if (typeof rule === 'function') {
                    if (!rule(value)) {
                        errors[fieldName] = message;
                        isValid = false;
                        break;
                    }
                } else if (rule instanceof RegExp) {
                    if (!rule.test(value)) {
                        errors[fieldName] = message;
                        isValid = false;
                        break;
                    }
                }
            }
        }
        
        this.displayErrors(errors);
        return isValid;
    }
    
    displayErrors(errors) {
        // 清除之前的错误
        this.form.querySelectorAll('.field-error').forEach(el => el.remove());
        this.form.querySelectorAll('.form-input.error').forEach(el => el.classList.remove('error'));
        
        // 显示新错误
        for (const [fieldName, message] of Object.entries(errors)) {
            const field = this.form.querySelector(`[name="${fieldName}"]`);
            if (field) {
                field.classList.add('error');
                
                const errorEl = document.createElement('div');
                errorEl.className = 'field-error';
                errorEl.textContent = message;
                errorEl.style.color = 'var(--danger-color)';
                errorEl.style.fontSize = '12px';
                errorEl.style.marginTop = '4px';
                
                field.parentNode.appendChild(errorEl);
            }
        }
    }
}

// 常用验证规则
const ValidationRules = {
    required: (value) => value.length > 0,
    minLength: (min) => (value) => value.length >= min,
    maxLength: (max) => (value) => value.length <= max,
    email: (value) => /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value),
    phone: (value) => /^1[3-9]\d{9}$/.test(value),
    number: (value) => /^\d+$/.test(value),
    url: (value) => /^https?:\/\/.+/.test(value)
};

// 页面加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 初始化工具提示
    initTooltips();
    
    // 初始化模态框
    initModals();
    
    // 初始化下拉菜单
    initDropdowns();
});

// 工具提示初始化
function initTooltips() {
    const tooltipElements = document.querySelectorAll('[data-tooltip]');
    tooltipElements.forEach(element => {
        element.addEventListener('mouseenter', showTooltip);
        element.addEventListener('mouseleave', hideTooltip);
    });
}

// 显示工具提示
function showTooltip(event) {
    const element = event.target;
    const text = element.getAttribute('data-tooltip');
    
    const tooltip = document.createElement('div');
    tooltip.className = 'tooltip';
    tooltip.textContent = text;
    tooltip.style.cssText = `
        position: absolute;
        background: rgba(0, 0, 0, 0.8);
        color: white;
        padding: 8px 12px;
        border-radius: 4px;
        font-size: 12px;
        white-space: nowrap;
        z-index: 10000;
        pointer-events: none;
    `;
    
    document.body.appendChild(tooltip);
    
    const rect = element.getBoundingClientRect();
    tooltip.style.left = rect.left + (rect.width / 2) - (tooltip.offsetWidth / 2) + 'px';
    tooltip.style.top = rect.top - tooltip.offsetHeight - 8 + 'px';
    
    element._tooltip = tooltip;
}

// 隐藏工具提示
function hideTooltip(event) {
    const element = event.target;
    if (element._tooltip) {
        document.body.removeChild(element._tooltip);
        delete element._tooltip;
    }
}

// 模态框初始化
function initModals() {
    // 点击遮罩关闭模态框
    document.addEventListener('click', function(event) {
        if (event.target.classList.contains('modal-overlay')) {
            closeModal(event.target.querySelector('.modal'));
        }
    });
    
    // ESC键关闭模态框
    document.addEventListener('keydown', function(event) {
        if (event.key === 'Escape') {
            const openModal = document.querySelector('.modal.show');
            if (openModal) {
                closeModal(openModal);
            }
        }
    });
}

// 打开模态框
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add('show');
        document.body.style.overflow = 'hidden';
    }
}

// 关闭模态框
function closeModal(modal) {
    if (typeof modal === 'string') {
        modal = document.getElementById(modal);
    }
    if (modal) {
        modal.classList.remove('show');
        document.body.style.overflow = '';
    }
}

// 下拉菜单初始化
function initDropdowns() {
    document.addEventListener('click', function(event) {
        // 关闭所有下拉菜单
        document.querySelectorAll('.dropdown-menu.show, .user-menu.show, .user-dropdown.show').forEach(menu => {
            const dropdown = menu.closest('.dropdown, .user-dropdown, .user-menu');
            if (dropdown && !dropdown.contains(event.target)) {
                menu.classList.remove('show');
            }
        });
    });
}

// 切换下拉菜单
function toggleDropdown(element) {
    const menu = element.nextElementSibling || element.querySelector('.dropdown-menu, .user-menu, .user-dropdown');
    if (menu) {
        menu.classList.toggle('show');
    }
}

// 本地存储封装
const Storage = {
    set(key, value) {
        try {
            localStorage.setItem(key, JSON.stringify(value));
            return true;
        } catch (error) {
            console.error('存储失败:', error);
            return false;
        }
    },
    
    get(key, defaultValue = null) {
        try {
            const item = localStorage.getItem(key);
            return item ? JSON.parse(item) : defaultValue;
        } catch (error) {
            console.error('读取存储失败:', error);
            return defaultValue;
        }
    },
    
    remove(key) {
        try {
            localStorage.removeItem(key);
            return true;
        } catch (error) {
            console.error('删除存储失败:', error);
            return false;
        }
    },
    
    clear() {
        try {
            localStorage.clear();
            return true;
        } catch (error) {
            console.error('清空存储失败:', error);
            return false;
        }
    }
};

// HTML转义函数
function escapeHtml(text) {
    if (typeof text !== 'string') return text;
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// 导出到全局
window.showMessage = showMessage;
window.formatNumber = formatNumber;
window.formatDate = formatDate;
window.formatTime = formatTime;
window.debounce = debounce;
window.throttle = throttle;
window.copyToClipboard = copyToClipboard;
window.downloadFile = downloadFile;
window.confirmDialog = confirmDialog;
window.loadingManager = loadingManager;
window.api = api;
window.FormValidator = FormValidator;
window.ValidationRules = ValidationRules;
window.Storage = Storage;
window.openModal = openModal;
window.closeModal = closeModal;
window.toggleDropdown = toggleDropdown;
window.escapeHtml = escapeHtml;

// ==================== 爬取工具功能 ====================

// 提取小说信息
async function extractNovels() {
    const url = document.getElementById('categoryUrl').value.trim();  // 去除首尾空格
    const limitInput = document.getElementById('extractLimit');
    const limit = limitInput ? parseInt(limitInput.value) || 0 : 0;
    
    if (!url) {
        showMessage('请输入分类页面URL', 'error');
        return;
    }
    
    const loading = document.getElementById('crawlLoading');
    const result = document.getElementById('crawlResult');
    
    loading.style.display = 'block';
    result.innerHTML = '';
    
    try {
        const response = await fetch(`/extract_novels?url=${encodeURIComponent(url)}&limit=${limit}`);
        const data = await response.json();
        
        if (data.error) {
            let errorHtml = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
            
            // 如果有建议URL，显示它们
            if (data.suggestions && data.suggestions.length > 0) {
                errorHtml += `
                    <div class="info-box" style="margin-top: 16px;">
                        <strong>建议尝试以下URL：</strong><br>
                        ${data.suggestions.map(url => `
                            <div style="margin: 8px 0;">
                                <a href="#" onclick="document.getElementById('categoryUrl').value='${url}'; return false;" 
                                   style="color: #4299e1; text-decoration: none;">
                                    ${url}
                                </a>
                                <button onclick="document.getElementById('categoryUrl').value='${url}'; extractNovels();" 
                                        style="margin-left: 8px; padding: 2px 8px; font-size: 12px; background: #4299e1; color: white; border: none; border-radius: 4px; cursor: pointer;">
                                    试试这个
                                </button>
                            </div>
                        `).join('')}
                    </div>
                `;
            }
            
            if (data.reason) {
                errorHtml += `<div style="margin-top: 12px; color: #666; font-size: 14px;">原因: ${data.reason}</div>`;
            }
            
            result.innerHTML = errorHtml;
            return;
        }
        
        // 收集所有小说（不分类显示）
        let allNovels = [];
        
        // 从分组结果中提取所有小说
        const results = data.results || {};
        Object.values(results).forEach(r => {
            if (r.novels) {
                allNovels = allNovels.concat(r.novels);
            }
        });
        
        const limitInfo = limit > 0 ? `（总数限制 ${limit}）` : '';
        result.innerHTML = `
            <div class="success">
                <i class="fas fa-check-circle"></i> 
                成功提取 <strong>${data.total_extracted || allNovels.length}</strong> 本小说，已保存 <strong>${data.total_saved || 0}</strong> 本到数据库${limitInfo}
            </div>
        ` + renderNovelsWithFavorite(allNovels, 0);
        
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 请求失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

// 按分类提取小说
async function extractCategories() {
    const url = document.getElementById('categoryUrl').value.trim();  // 去除首尾空格
    const limitInput = document.getElementById('extractLimit');
    const limit = limitInput ? parseInt(limitInput.value) || 0 : 0;
    
    if (!url) {
        showMessage('请输入分类页面URL（包含分类导航）', 'error');
        return;
    }
    
    const loading = document.getElementById('crawlLoading');
    const result = document.getElementById('crawlResult');
    loading.style.display = 'block';
    result.innerHTML = '';
    
    try {
        const response = await fetch(`/extract_categories?url=${encodeURIComponent(url)}&limit=${limit}`);
        const data = await response.json();
        
        if (data.error) {
            let errorHtml = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
            
            // 如果有建议URL，显示它们
            if (data.suggestions && data.suggestions.length > 0) {
                errorHtml += `
                    <div class="info-box" style="margin-top: 16px;">
                        <strong>建议尝试以下URL：</strong><br>
                        ${data.suggestions.map(url => `
                            <div style="margin: 8px 0;">
                                <a href="#" onclick="document.getElementById('categoryUrl').value='${url}'; return false;" 
                                   style="color: #4299e1; text-decoration: none;">
                                    ${url}
                                </a>
                                <button onclick="document.getElementById('categoryUrl').value='${url}'; extractCategories();" 
                                        style="margin-left: 8px; padding: 2px 8px; font-size: 12px; background: #4299e1; color: white; border: none; border-radius: 4px; cursor: pointer;">
                                    试试这个
                                </button>
                            </div>
                        `).join('')}
                    </div>
                `;
            }
            
            if (data.reason) {
                errorHtml += `<div style="margin-top: 12px; color: #666; font-size: 14px;">原因: ${data.reason}</div>`;
            }
            
            result.innerHTML = errorHtml;
            return;
        }
        
        if (data.page_type === 'homepage' || data.page_type === 'ranking') {
            const results = data.results || {};
            const categories = Object.keys(results);
            const pageTypeText = data.page_type === 'homepage' ? '个分类' : '个排行榜分类';
            result.innerHTML = `
                <div class="success">
                    <i class="fas fa-check-circle"></i>
                    已处理 <strong>${data.total_categories || categories.length}</strong> ${pageTypeText}，合计入库 <strong>${data.total_saved || 0}</strong> 本（每分类限制 ${limit || '无限制'}）
                </div>
                <div class="result-box">
                    ${categories.map(categoryName => {
                        const r = results[categoryName];
                        const novels = r.novels || [];
                        const categoryUrl = r.category_url || '#';
                        const displayCategory = r.category || categoryName;
                        return renderCategoryResult(categoryName, r, novels, categoryUrl, displayCategory, data.page_type);
                    }).join('')}
                </div>
            `;
        } else {
            const categoryInfo = data.category ? `，分类: <strong>${data.category}</strong>` : '';
            result.innerHTML = `
                <div class="success">
                    <i class="fas fa-check-circle"></i>
                    成功提取 <strong>${data.total}</strong> 本小说，已保存 <strong>${data.saved}</strong> 本到数据库${categoryInfo}
                </div>
                ${renderNovelsTable(data.novels || [])}
            `;
        }
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 请求失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}
// 下载章节功能
function calculateSimilarity(str1, str2) {
    // 简单的字符串相似度计算
    if (!str1 || !str2) return 0;
    
    const set1 = new Set(str1.toLowerCase());
    const set2 = new Set(str2.toLowerCase());
    
    const intersection = new Set([...set1].filter(x => set2.has(x)));
    const union = new Set([...set1, ...set2]);
    
    return intersection.size / union.size;
}

async function downloadChapters(merge = false) {
    const bookIdInput = document.getElementById('bookId');
    const bookTitleInput = document.getElementById('bookTitle');
    const startChapterInput = document.getElementById('startChapter');
    const endChapterInput = document.getElementById('endChapter');
    const autoFavoriteInput = document.getElementById('autoFavorite');
    const loading = document.getElementById('chapterLoading');
    const result = document.getElementById('chapterResult');
    
    if (!bookIdInput || !startChapterInput || !endChapterInput || !loading || !result) {
        showMessage('无法找到下载配置元素', 'error');
        return;
    }
    
    const bookId = bookIdInput.value.trim();
    const bookTitle = bookTitleInput ? bookTitleInput.value.trim() : '';
    const startChapter = parseInt(startChapterInput.value) || 1;
    const endChapter = parseInt(endChapterInput.value) || 10;
    const autoFavorite = autoFavoriteInput ? autoFavoriteInput.checked : false;
    
    if (!bookId) {
        showMessage('请输入书籍ID', 'error');
        return;
    }
    
    // 检查已知的问题书籍ID

    
    if (startChapter < 1) {
        showMessage('起始章节必须大于0', 'error');
        return;
    }
    
    if (endChapter < startChapter) {
        showMessage('结束章节不能小于起始章节', 'error');
        return;
    }
    
    if (endChapter - startChapter + 1 > 100) {
        showMessage('一次最多下载100章', 'error');
        return;
    }
    
    loading.style.display = 'block';
    result.innerHTML = '';
    
    try {
        // 如果用户输入了书籍标题，验证ID和标题是否匹配
        if (bookTitle && bookTitle.length > 2) {
            try {
                const verifyResponse = await fetch(`/debug/book/${bookId}`);
                const verifyData = await verifyResponse.json();
                
                if (verifyData.parsed_data && verifyData.parsed_data.title) {
                    const apiTitle = verifyData.parsed_data.title;
                    const userTitle = bookTitle;
                    
                    // 简单的标题相似性检查
                    const similarity = calculateSimilarity(apiTitle, userTitle);
                    
                    if (similarity < 0.3) {
                        const confirmed = confirm(
                            `⚠️ 书籍信息不匹配警告：\n\n` +
                            `您输入的标题：${userTitle}\n` +
                            `API返回的标题：${apiTitle}\n` +
                            `作者：${verifyData.parsed_data.author}\n` +
                            `分类：${verifyData.parsed_data.category}\n\n` +
                            `标题相似度很低，可能不是同一本书！\n` +
                            `实际下载的将是《${apiTitle}》的章节。\n\n` +
                            `建议：\n` +
                            `1. 检查书籍ID是否正确\n` +
                            `2. 或者清空书籍标题框\n\n` +
                            `是否仍要继续下载《${apiTitle}》？`
                        );
                        
                        if (!confirmed) {
                            showMessage('已取消下载', 'info');
                            return;
                        }
                    }
                }
            } catch (verifyError) {
                console.log('书籍验证失败:', verifyError);
                // 验证失败不阻止下载，继续执行
            }
        }
        
        const params = new URLSearchParams({
            book_id: bookId,
            start: startChapter.toString(),
            end: endChapter.toString(),
            merge: merge.toString(),
            book_title: bookTitle || `书籍_${bookId}`
        });
        
        const response = await fetch(`/download_chapters?${params.toString()}`);
        const data = await response.json();
        
        if (data.error) {
            // 特殊处理数据不匹配错误
            if (data.details && data.details.web_title) {
                result.innerHTML = `
                    <div class="error">
                        <i class="fas fa-exclamation-triangle"></i> 
                        <strong>数据不匹配错误</strong>
                        <div style="margin-top: 12px;">
                            <p><strong>问题：</strong>${data.error}</p>
                            <div style="background: #f8f9fa; padding: 12px; border-radius: 4px; margin: 12px 0;">
                                <p><strong>网页信息：</strong></p>
                                <ul>
                                    <li>标题：${data.details.web_title}</li>
                                    <li>分类：${data.details.web_category}</li>
                                </ul>
                                <p><strong>API返回：</strong></p>
                                <ul>
                                    <li>章节标题：${data.details.api_chapter_title}</li>
                                    <li>预期关键词：${data.details.expected_keywords.join(', ')}</li>
                                </ul>
                            </div>
                            <p><strong>建议：</strong>${data.suggestion}</p>
                        </div>
                    </div>
                `;
            } else {
                result.innerHTML = `
                    <div class="error">
                        <i class="fas fa-exclamation-circle"></i> 
                        ${data.error}
                        ${data.traceback ? `<details style="margin-top: 10px; font-size: 12px;"><summary>错误详情</summary><pre style="white-space: pre-wrap; font-size: 11px;">${data.traceback}</pre></details>` : ''}
                    </div>
                `;
            }
            return;
        }
        
        if (!data.success) {
            result.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> 下载失败</div>`;
            return;
        }
        
        // 如果启用自动收藏且下载成功，添加到收藏
        if (autoFavorite && data.success) {
            try {
                const favoriteResponse = await fetch('/api/favorites/add', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        book_id: data.db_book_id != null ? data.db_book_id : parseInt(bookId, 10),
                        book_title: data.book_info ? data.book_info.title : (bookTitle || `书籍_${bookId}`),
                        book_author: data.book_info ? data.book_info.author : '未知作者'
                    })
                });
                
                const favoriteData = await favoriteResponse.json();
                
                if (favoriteResponse.ok) {
                    showMessage('已自动添加到收藏', 'success');
                } else if (favoriteData.need_login) {
                    showMessage('收藏功能需要登录，请先登录', 'warning');
                } else {
                    console.log('自动收藏失败:', favoriteData.error);
                }
            } catch (favoriteError) {
                console.log('自动收藏失败:', favoriteError);
            }
        }
        
        result.innerHTML = renderDownloadResult(data);
        
        // 如果发生了ID重定向，显示提示
        if (data.id_redirected) {
            const redirectWarning = document.createElement('div');
            redirectWarning.className = 'info-box';
            redirectWarning.style.marginTop = '16px';
            redirectWarning.innerHTML = `
                <strong>📍 书籍ID重定向提示：</strong><br>
                输入ID: <code>${data.book_id}</code> → 实际ID: <code>${data.actual_book_id}</code><br>
                实际下载的是：《${data.book_info.title}》by ${data.book_info.author}<br>
                <small style="color: #666;">这通常是因为网站更新了ID系统或合并了书籍数据</small>
            `;
            result.appendChild(redirectWarning);
        }
        
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 下载失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

// 分析单本小说
async function analyzeBook() {
    const input = document.getElementById('analyzeBookInput');
    const loading = document.getElementById('analyzeBookLoading');
    const result = document.getElementById('analyzeBookResult');
    
    if (!input || !loading || !result) {
        showMessage('无法找到分析元素', 'error');
        return;
    }
    
    const query = input.value.trim();
    if (!query) {
        showMessage('请输入书名或书籍ID', 'error');
        return;
    }
    
    loading.style.display = 'block';
    result.innerHTML = '';
    
    try {
        const response = await fetch(`/analyze/book?query=${encodeURIComponent(query)}`);
        const data = await response.json();
        
        if (data.error) {
            result.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
            return;
        }
        
        result.innerHTML = renderBookAnalysis(data);
        
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 分析失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

// 加载分类分析
async function loadCategoryAnalysis() {
    const resultDiv = document.getElementById('categoryAnalysisResult');
    const limitInput = document.getElementById('categoryAnalysisLimit');
    
    if (!resultDiv) return;
    
    const limit = limitInput ? parseInt(limitInput.value) || 20 : 20;
    
    resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';
    
    try {
        // 首先获取分类列表
        const categoriesResponse = await fetch('/analyze/categories');
        const categoriesData = await categoriesResponse.json();
        
        if (categoriesData.error) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${categoriesData.error}</div>`;
            return;
        }
        
        const categories = categoriesData.categories || [];
        
        if (categories.length === 0) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> 暂无分类数据</div>`;
            return;
        }
        
        // 显示分类选择界面
        resultDiv.innerHTML = `
            <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
                <strong>选择分类进行分析</strong>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; margin-bottom: 20px;">
                ${categories.map(cat => `
                    <div onclick="analyzeCategory('${cat.name}')" 
                         style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px; cursor: pointer; transition: all 0.3s;"
                         onmouseover="this.style.background='#f5f5f5'; this.style.borderColor='var(--primary-color)';"
                         onmouseout="this.style.background='white'; this.style.borderColor='var(--border-color)';">
                        <div style="font-weight: bold; color: var(--primary-color); margin-bottom: 4px;">${cat.name}</div>
                        <div style="font-size: 12px; color: var(--text-secondary);">${cat.count} 本书</div>
                    </div>
                `).join('')}
            </div>
        `;
        
    } catch (error) {
        resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${error.message}</div>`;
    }
}

// 分析指定分类
async function analyzeCategory(categoryName) {
    const resultDiv = document.getElementById('categoryAnalysisResult');
    const limitInput = document.getElementById('categoryAnalysisLimit');
    
    if (!resultDiv) return;
    
    const limit = limitInput ? parseInt(limitInput.value) || 20 : 20;
    
    resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;"><i class="fas fa-spinner fa-spin"></i> 分析中...</div>';
    
    try {
        const response = await fetch(`/analyze/category?category=${encodeURIComponent(categoryName)}&limit=${limit}`);
        const data = await response.json();
        
        if (data.error) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
            return;
        }
        
        resultDiv.innerHTML = renderCategoryAnalysis(data);
        
    } catch (error) {
        resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 分析失败：${error.message}</div>`;
    }
}

// 导出数据
async function exportData(format) {
    const scopeSelect = document.getElementById('exportScope');
    const limitInput = document.getElementById('exportLimit');
    
    if (!scopeSelect || !limitInput) {
        showMessage('无法找到导出配置元素', 'error');
        return;
    }
    
    const scope = scopeSelect.value || 'all';
    const limit = parseInt(limitInput.value) || 0;
    
    // 收集选中的字段
    const fields = [];
    const fieldCheckboxes = [
        { id: 'exportField_title', name: 'title' },
        { id: 'exportField_author', name: 'author' },
        { id: 'exportField_category', name: 'category' },
        { id: 'exportField_status', name: 'status' },
        { id: 'exportField_word_count', name: 'word_count' },
        { id: 'exportField_last_update', name: 'last_update' },
        { id: 'exportField_latest_chapter', name: 'latest_chapter' },
        { id: 'exportField_source_url', name: 'source_url' }
    ];
    
    for (const field of fieldCheckboxes) {
        const checkbox = document.getElementById(field.id);
        if (checkbox && checkbox.checked) {
            fields.push(field.name);
        }
    }
    
    if (fields.length === 0) {
        showMessage('请至少选择一个导出字段', 'error');
        return;
    }
    
    const params = new URLSearchParams({
        format: format,
        scope: scope,
        fields: fields.join(','),
        limit: limit.toString()
    });
    
    const url = `/export/books?${params.toString()}`;
    downloadFile(url);
    showMessage('导出已开始', 'success');
}

// 重置模块函数
function resetExtractModule() {
    document.getElementById('categoryUrl').value = '';
    document.getElementById('extractLimit').value = '100';
    document.getElementById('crawlResult').innerHTML = '';
}

function resetChapterModule() {
    document.getElementById('bookId').value = '';
    document.getElementById('bookTitle').value = '';
    document.getElementById('startChapter').value = '1';
    document.getElementById('endChapter').value = '10';
    document.getElementById('chapterResult').innerHTML = '';
}

function resetAnalyzeBookModule() {
    document.getElementById('analyzeBookInput').value = '';
    document.getElementById('analyzeBookResult').innerHTML = '';
}

function resetCategoryAnalysisModule() {
    document.getElementById('categoryAnalysisLimit').value = '20';
    document.getElementById('categoryAnalysisResult').innerHTML = '';
}

function resetExportModule() {
    document.getElementById('exportScope').value = 'all';
    document.getElementById('exportLimit').value = '0';
    // 重置所有复选框为选中状态
    const checkboxes = document.querySelectorAll('[id^="exportField_"]');
    checkboxes.forEach(cb => cb.checked = true);
}

// 收藏功能 - 简化版本
async function toggleFavorite(bookId, button) {
    console.log('=== 开始收藏操作 ===');
    console.log('书籍ID:', bookId);
    console.log('按钮元素:', button);
    
    try {
        // 首先检查当前收藏状态
        const checkResp = await fetch(`/api/favorites/check?book_id=${bookId}`);
        const checkData = await checkResp.json();
        
        if (checkData.need_login) {
            showMessage('收藏功能需要登录，请先登录', 'warning');
            // 可以在这里添加跳转到登录页面的逻辑
            setTimeout(() => {
                window.location.href = '/admin/login';
            }, 2000);
            return;
        }
        
        if (!checkResp.ok) {
            throw new Error(checkData.error || '检查收藏状态失败');
        }
        
        const isAlreadyFavorited = checkData.is_favorite;
        console.log('是否已收藏:', isAlreadyFavorited);
        
        if (isAlreadyFavorited) {
            // 取消收藏
            console.log('执行取消收藏');
            
            const removeResp = await fetch('/api/favorites/remove', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId })
            });
            const removeData = await removeResp.json();
            console.log('后端取消收藏结果:', removeData);
            
            if (removeData.need_login) {
                showMessage('收藏功能需要登录，请先登录', 'warning');
                setTimeout(() => {
                    window.location.href = '/admin/login';
                }, 2000);
                return;
            }
            
            if (removeData.success) {
                button.innerHTML = '<i class="far fa-heart"></i> 收藏';
                button.style.color = '';
                showMessage('已取消收藏', 'success');
            } else {
                throw new Error(removeData.error || '取消收藏失败');
            }
        } else {
            // 添加收藏
            console.log('执行添加收藏');
            
            const addResp = await fetch('/api/favorites/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId })
            });
            const addData = await addResp.json();
            console.log('后端添加收藏结果:', addData);
            
            if (addData.need_login) {
                showMessage('收藏功能需要登录，请先登录', 'warning');
                setTimeout(() => {
                    window.location.href = '/admin/login';
                }, 2000);
                return;
            }
            
            if (addData.success) {
                button.innerHTML = '<i class="fas fa-heart"></i> 已收藏';
                button.style.color = '#e74c3c';
                showMessage(addData.message || '已添加收藏', 'success');
            } else {
                throw new Error(addData.error || '添加收藏失败');
            }
        }
    } catch (error) {
        console.error('收藏操作异常:', error);
        showMessage('操作失败：' + error.message, 'error');
    }
    
    console.log('=== 收藏操作结束 ===');
}

// 初始化收藏按钮状态
function initializeFavoriteButtons() {
    const favoritesData = localStorage.getItem('novelFavorites');
    const favorites = favoritesData ? JSON.parse(favoritesData) : [];
    
    // 查找所有收藏按钮并更新状态
    document.querySelectorAll('button[onclick*="toggleFavorite"]').forEach(button => {
        const onclickAttr = button.getAttribute('onclick');
        const bookIdMatch = onclickAttr.match(/toggleFavorite\((\d+)/);
        
        if (bookIdMatch) {
            const bookId = parseInt(bookIdMatch[1]);
            const isFavorited = favorites.some(fav => fav.id === bookId);
            
            if (isFavorited) {
                button.innerHTML = '<i class="fas fa-heart"></i> 已收藏';
                button.style.color = '#e74c3c';
            } else {
                button.innerHTML = '<i class="far fa-heart"></i> 收藏';
                button.style.color = '';
            }
        }
    });
}

// 页面加载完成后初始化收藏按钮状态
document.addEventListener('DOMContentLoaded', function() {
    // 延迟执行，确保动态内容已加载
    setTimeout(initializeFavoriteButtons, 500);
});
// ==================== 渲染函数 ====================

// 渲染小说列表（带收藏功能）
function renderNovelsWithFavorite(novels, limit) {
    const displayNovels = limit > 0 ? novels.slice(0, limit) : novels;
    const html = `
        <div class="result-box">
            <table style="width: 100%; border-collapse: collapse;">
                <thead>
                    <tr style="border-bottom: 2px solid var(--border-color);">
                        <th style="padding: 8px; text-align: left; width: 50px;">#</th>
                        <th style="padding: 8px; text-align: left;">标题</th>
                        <th style="padding: 8px; text-align: left; width: 80px;">分类</th>
                        <th style="padding: 8px; text-align: left; width: 150px;">操作</th>
                    </tr>
                </thead>
                <tbody>
                    ${displayNovels.map((n, i) => `
                        <tr style="border-bottom: 1px solid var(--border-color);">
                            <td style="padding: 8px;">${i + 1}</td>
                            <td style="padding: 8px;"><strong>${n.title}</strong></td>
                            <td style="padding: 8px;">${n.category || '-'}</td>
                            <td style="padding: 8px;">
                                <a href="${n.source_url || '#'}" target="_blank" class="link" style="font-size: 12px; margin-right: 8px;">
                                    <i class="fas fa-external-link-alt"></i> 访问
                                </a>
                                ${n.book_id ? `
                                    <button onclick="toggleFavorite(${n.book_id}, this)" class="btn-favorite" style="font-size: 12px; padding: 4px 8px; border: 1px solid #ddd; background: white; cursor: pointer; border-radius: 4px;">
                                        <i class="far fa-heart"></i> 收藏
                                    </button>
                                ` : ''}
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        </div>
    `;
    
    // 渲染完成后初始化收藏按钮状态
    setTimeout(initializeFavoriteButtons, 100);
    
    return html;
}

// 渲染分类结果
function renderCategoryResult(categoryName, r, novels, categoryUrl, displayCategory, pageType) {
    return `
        <div style="margin-bottom: 18px; padding-bottom: 12px; border-bottom: 1px solid var(--border-color);">
            <div style="display:flex; justify-content: space-between; align-items:center; gap: 12px;">
                <div>
                    <strong>${categoryName}</strong>
                    <span style="color: var(--text-secondary); font-size: 12px; margin-left: 8px;">
                        ${pageType === 'homepage' ? '' : '分类: ' + displayCategory + ' | '}总数 ${r.total || 0}，入库 ${r.saved || 0}
                    </span>
                </div>
                ${categoryUrl !== '#' ? `
                    <a class="link" href="${categoryUrl}" target="_blank" style="font-size: 12px;">
                        <i class="fas fa-external-link-alt"></i> 打开分类
                    </a>
                ` : ''}
            </div>
            <div style="margin-top: 10px; max-height: 220px; overflow-y: auto;">
                ${renderNovelsTable(novels)}
            </div>
        </div>
    `;
}

// 渲染小说表格
function renderNovelsTable(novels) {
    if (!novels || novels.length === 0) {
        return `
            <div style="text-align: center; padding: 16px; color: var(--text-secondary);">
                暂无数据
            </div>
        `;
    }
    
    const html = `
        <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
            <thead style="position: sticky; top: 0; background: white;">
                <tr style="border-bottom: 2px solid var(--border-color);">
                    <th style="padding: 8px; text-align: left; width: 50px;">#</th>
                    <th style="padding: 8px; text-align: left;">标题</th>
                    <th style="padding: 8px; text-align: left; width: 80px;">分类</th>
                    <th style="padding: 8px; text-align: left; width: 150px;">操作</th>
                </tr>
            </thead>
            <tbody>
                ${novels.map((n, i) => `
                    <tr style="border-bottom: 1px solid var(--border-color);">
                        <td style="padding: 8px;">${i + 1}</td>
                        <td style="padding: 8px;"><strong>${n.title}</strong></td>
                        <td style="padding: 8px;">${n.category || '-'}</td>
                        <td style="padding: 8px;">
                            <a href="${n.source_url || '#'}" target="_blank" class="link" style="font-size: 12px; margin-right: 8px;">
                                <i class="fas fa-external-link-alt"></i> 访问
                            </a>
                            ${n.book_id ? `
                                <button onclick="toggleFavorite(${n.book_id}, this)" class="btn-favorite" style="font-size: 12px; padding: 4px 8px; border: 1px solid #ddd; background: white; cursor: pointer; border-radius: 4px;">
                                    <i class="far fa-heart"></i> 收藏
                                </button>
                            ` : ''}
                        </td>
                    </tr>
                `).join('')}
            </tbody>
        </table>
    `;
    
    // 渲染完成后初始化收藏按钮状态
    setTimeout(initializeFavoriteButtons, 100);
    
    return html;
}
// 渲染下载结果
function renderDownloadResult(data) {
    let resultHtml = `
        <div class="success">
            <i class="fas fa-check-circle"></i> 
            下载完成！
        </div>
    `;
    
    // 显示书籍信息（如果有）
    if (data.book_info) {
        const bookInfo = data.book_info;
        resultHtml += `
            <div class="result-box" style="margin-top: 16px;">
                <div style="margin-bottom: 12px;">
                    <strong><i class="fas fa-book"></i> 书籍信息：</strong>
                </div>
                <div style="background: white; border: 1px solid var(--border-color); border-radius: 8px; padding: 16px;">
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px;">
                        <div>
                            <div style="color: var(--text-secondary); font-size: 12px;">书名</div>
                            <div style="font-weight: bold; color: var(--text-primary);">${escapeHtml(bookInfo.title || '未知')}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-secondary); font-size: 12px;">作者</div>
                            <div style="font-weight: bold; color: var(--text-primary);">${escapeHtml(bookInfo.author || '未知')}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-secondary); font-size: 12px;">分类</div>
                            <div style="font-weight: bold; color: var(--text-primary);">${escapeHtml(bookInfo.category || '未分类')}</div>
                        </div>
                        <div>
                            <div style="color: var(--text-secondary); font-size: 12px;">状态</div>
                            <div style="font-weight: bold; color: var(--text-primary);">${escapeHtml(bookInfo.status || '未知')}</div>
                        </div>
                    </div>
                    ${bookInfo.latest_chapter ? `
                        <div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-color);">
                            <div style="color: var(--text-secondary); font-size: 12px;">最新章节</div>
                            <div style="font-weight: bold; color: var(--text-primary);">${escapeHtml(bookInfo.latest_chapter)}</div>
                        </div>
                    ` : ''}
                </div>
            </div>
        `;
    }
    
    resultHtml += `
        <div class="result-box" style="margin-top: 16px;">
            <div style="margin-bottom: 12px;">
                <strong><i class="fas fa-chart-bar"></i> 下载统计：</strong>
            </div>
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px;">
                <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                    <div style="color: var(--text-secondary); font-size: 12px;">成功下载</div>
                    <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${data.total || 0} 章</div>
                </div>
                <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                    <div style="color: var(--text-secondary); font-size: 12px;">失败章节</div>
                    <div style="font-size: 24px; font-weight: bold; color: ${data.failed > 0 ? '#e74c3c' : 'var(--primary-color)'};">${data.failed || 0} 章</div>
                </div>
                <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                    <div style="color: var(--text-secondary); font-size: 12px;">保存到数据库</div>
                    <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${data.saved_to_db || 0} 章</div>
                </div>
                ${data.total_chars ? `
                    <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                        <div style="color: var(--text-secondary); font-size: 12px;">总字数</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${formatNumber(data.total_chars)}</div>
                    </div>
                ` : ''}
            </div>
    `;
    
    if (data.failed > 0 && data.failed_chapters && data.failed_chapters.length > 0) {
        resultHtml += `
            <div style="margin-bottom: 12px;">
                <strong>失败章节：</strong>
                <span style="color: var(--text-secondary); font-size: 12px;">
                    ${data.failed_chapters.join(', ')}
                </span>
            </div>
        `;
    }
    
    if (data.merged) {
        resultHtml += `
            <div style="margin-top: 16px; padding: 12px; background: #f8fafc; border-radius: 8px;">
                <div style="margin-bottom: 8px;">
                    <strong><i class="fas fa-file-alt"></i> 合并文件：</strong> ${data.filename || '未知文件名'}
                </div>
                <div style="color: var(--text-secondary); font-size: 12px; margin-bottom: 8px;">
                    <i class="fas fa-folder"></i> 文件已保存到 C:\NovelDownloads
                </div>
                <button onclick="downloadChapterFile('${data.filename}')" class="btn btn-primary" style="font-size: 12px; padding: 6px 12px;">
                    <i class="fas fa-download"></i> 下载文件
                </button>
            </div>
        `;
    } else {
        if (data.filenames && data.filenames.length > 0) {
            resultHtml += `
                <div style="margin-top: 16px;">
                    <strong><i class="fas fa-files"></i> 下载的文件（${data.filenames.length} 个）：</strong>
                    <div style="margin-top: 8px; max-height: 200px; overflow-y: auto; border: 1px solid var(--border-color); border-radius: 4px; padding: 8px;">
                        ${data.filenames.map((filename, index) => `
                            <div style="padding: 4px 0; display: flex; justify-content: space-between; align-items: center; border-bottom: ${index < data.filenames.length - 1 ? '1px solid var(--border-color);' : 'none'};">
                                <span style="font-size: 12px;">${filename}</span>
                                <button onclick="downloadChapterFile('${filename}')" class="btn btn-primary" style="font-size: 11px; padding: 4px 8px;">
                                    <i class="fas fa-download"></i> 下载
                                </button>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }
    }
    
    resultHtml += `
            <div style="margin-top: 16px; padding: 12px; background: #e8f5e9; border-radius: 8px; font-size: 12px; color: #2e7d32;">
                <i class="fas fa-database"></i> 
                章节内容已自动保存到数据库，书籍ID: ${data.db_book_id ?? data.book_id ?? '未知'}
                ${data.book_info ? `，书籍信息已更新` : ''}
            </div>
        </div>
    `;
    
    return resultHtml;
}
async function downloadChapterFile(filename) {
    try {
        const url = `/download_file?filename=${encodeURIComponent(filename)}&dir=chapters`;
        downloadFile(url, filename);
        showMessage('下载已开始', 'success');
    } catch (error) {
        showMessage('下载失败：' + error.message, 'error');
    }
}

// 渲染书籍分析结果
function renderBookAnalysis(data) {
    const book = data.book || {};
    const stats = data.stats || {};
    const distribution = stats.distribution || {};
    
    return `
        <div class="result-box">
            <div style="margin-bottom: 20px; padding: 16px; background: #f8fafc; border-radius: 8px;">
                <h3 style="margin: 0 0 12px 0; color: var(--primary-color);">
                    <i class="fas fa-book"></i> ${book.title || '未知书名'}
                </h3>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; font-size: 13px;">
                    ${book.author ? `<div><strong>作者：</strong>${book.author}</div>` : ''}
                    ${book.category ? `<div><strong>分类：</strong>${book.category}</div>` : ''}
                    ${book.status ? `<div><strong>状态：</strong>${book.status}</div>` : ''}
                    ${book.word_count ? `<div><strong>字数：</strong>${formatNumber(book.word_count)}</div>` : ''}
                    ${book.last_update ? `<div><strong>更新：</strong>${book.last_update}</div>` : ''}
                    ${book.latest_chapter ? `<div><strong>最新章节：</strong>${book.latest_chapter}</div>` : ''}
                </div>
                ${book.intro ? `
                    <div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid var(--border-color);">
                        <strong>简介：</strong>
                        <p style="margin: 8px 0 0 0; color: var(--text-secondary); line-height: 1.6;">${book.intro}</p>
                    </div>
                ` : ''}
                <div style="margin-top: 12px; display: flex; gap: 8px;">
                    ${book.source_url ? `
                        <a href="${book.source_url}" target="_blank" class="link" style="font-size: 12px;">
                            <i class="fas fa-external-link-alt"></i> 访问源网站
                        </a>
                    ` : ''}
                    ${book.id ? `
                        <button onclick="toggleFavorite(${book.id}, this)" class="btn-favorite" style="font-size: 12px; padding: 4px 8px; border: 1px solid #ddd; background: white; cursor: pointer; border-radius: 4px;">
                            <i class="far fa-heart"></i> 收藏
                        </button>
                    ` : ''}
                </div>
            </div>
            
            <div style="margin-bottom: 20px;">
                <h4 style="margin: 0 0 12px 0;"><i class="fas fa-chart-bar"></i> 统计信息</h4>
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px;">
                    <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                        <div style="color: var(--text-secondary); font-size: 12px;">章节总数</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${stats.total_chapters || 0}</div>
                    </div>
                    <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                        <div style="color: var(--text-secondary); font-size: 12px;">总字数</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${formatNumber(stats.total_chars || 0)}</div>
                    </div>
                    <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                        <div style="color: var(--text-secondary); font-size: 12px;">平均字数/章</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${formatNumber(stats.avg_chars_per_chapter || 0)}</div>
                    </div>
                </div>
            </div>
            
            ${Object.keys(distribution).length > 0 ? `
                <div>
                    <h4 style="margin: 0 0 12px 0;"><i class="fas fa-chart-pie"></i> 章节字数分布</h4>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 8px;">
                        ${Object.entries(distribution).map(([range, count]) => `
                            <div style="padding: 10px; background: white; border: 1px solid var(--border-color); border-radius: 8px; text-align: center;">
                                <div style="font-size: 20px; font-weight: bold; color: var(--primary-color);">${count}</div>
                                <div style="font-size: 11px; color: var(--text-secondary); margin-top: 4px;">${range} 字</div>
                            </div>
                        `).join('')}
                    </div>
                </div>
            ` : ''}
        </div>
    `;
}

// 渲染分类分析结果
function renderCategoryAnalysis(data) {
    const books = data.books || [];
    const stats = data.stats || {};
    const categoryName = data.category || '未知分类';
    const debug = data.debug || {};

    // 显示调试信息
    console.log('=== 分类分析调试信息 ===');
    console.log('全局章节总数:', debug.global_chapters);
    console.log('有内容的章节数:', debug.chapters_with_content);
    console.log('全局总字数:', debug.global_chars);
    console.log('分类书籍数量:', debug.category_books_count);
    console.log('示例书籍:', debug.sample_books);

    // 计算统计信息
    const totalChapters = books.reduce((sum, book) => sum + (parseInt(book.chapter_count) || 0), 0);
    const totalWords = books.reduce((sum, book) => sum + (parseInt(book.total_chars) || 0), 0);
    const completedBooks = books.filter(book => book.status && book.status.includes('完本')).length;
    const ongoingBooks = books.filter(book => book.status && book.status.includes('连载')).length;

    let html = `
        <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
            <strong>分类：${categoryName}</strong>
        </div>

        <!-- 调试信息 -->
        <div style="margin-bottom: 16px; padding: 12px; background: #fff3cd; border-left: 4px solid #ffc107; border-radius: 4px; font-size: 12px;">
            <strong>调试信息：</strong>
            <div>全局章节: ${debug.global_chapters || 0}, 有内容: ${debug.chapters_with_content || 0}, 总字数: ${formatNumber(debug.global_chars || 0)}</div>
            <div>分类书籍: ${debug.category_books_count || 0}本</div>
            ${debug.sample_books ? debug.sample_books.map(book => 
                `<div>《${book.title}》: ${book.chapter_count}章, ${formatNumber(book.total_chars)}字</div>`
            ).join('') : ''}
        </div>

        <!-- 统计信息 -->
        <div style="margin-bottom: 20px; padding: 16px; background: #f8fafc; border-radius: 8px;">
            <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 16px;">
                <div>
                    <div style="color: var(--text-secondary); font-size: 12px;">书籍总数</div>
                    <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${stats.total_books || 0}</div>
                </div>
                <div>
                    <div style="color: var(--text-secondary); font-size: 12px;">完结书籍</div>
                    <div style="font-size: 24px; font-weight: bold; color: #4caf50;">${stats.completed_books || 0}</div>
                </div>
                <div>
                    <div style="color: var(--text-secondary); font-size: 12px;">连载书籍</div>
                    <div style="font-size: 24px; font-weight: bold; color: #ff9800;">${stats.ongoing_books || 0}</div>
                </div>
                <div>
                    <div style="color: var(--text-secondary); font-size: 12px;">总章节数</div>
                    <div style="font-size: 24px; font-weight: bold; color: #2196f3;">${stats.total_chapters || 0}</div>
                </div>
                <div>
                    <div style="color: var(--text-secondary); font-size: 12px;">总字数</div>
                    <div style="font-size: 24px; font-weight: bold; color: #9c27b0;">${formatNumber(stats.total_chars || 0)}</div>
                </div>
                <div>
                    <div style="color: var(--text-secondary); font-size: 12px;">平均字数/章</div>
                    <div style="font-size: 24px; font-weight: bold; color: #f44336;">${formatNumber(stats.avg_chars_per_chapter || 0)}</div>
                </div>
            </div>
        </div>

        <!-- 书籍列表 -->
        <div style="padding: 16px; background: #f0f8ff; border: 1px solid #b3d9ff; border-radius: 8px;">
            <div style="margin-bottom: 12px;">
                <strong>书籍列表（${books.length}本）</strong>
            </div>
            <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px 16px; font-size: 13px;">
                ${books.map((book, index) => `
                    <div style="padding: 4px 0; border-bottom: 1px dotted #ccc;">
                        <a href="${book.source_url || '#'}" target="_blank" 
                           style="color: #1976d2; text-decoration: underline; text-decoration-style: solid;">
                            ${book.title || '未知书名'}
                        </a>
                        <div style="font-size: 11px; color: #666;">
                            ${book.chapter_count || 0}章 | ${formatNumber(book.total_chars || 0)}字 | ${book.status || '未知'}
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;

    return html;
}

// 导出爬取工具函数到全局
window.extractNovels = extractNovels;
window.extractCategories = extractCategories;
window.downloadChapters = downloadChapters;
window.analyzeBook = analyzeBook;
window.loadCategoryAnalysis = loadCategoryAnalysis;
window.analyzeCategory = analyzeCategory;
window.exportData = exportData;
window.resetExtractModule = resetExtractModule;
window.resetChapterModule = resetChapterModule;
window.resetAnalyzeBookModule = resetAnalyzeBookModule;
window.resetCategoryAnalysisModule = resetCategoryAnalysisModule;
window.resetExportModule = resetExportModule;
window.toggleFavorite = toggleFavorite;
window.downloadChapterFile = downloadChapterFile;