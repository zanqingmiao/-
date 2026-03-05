let extractedNovelsData = [];
let currentPage = 1;
let currentKeyword = '';
const perPage = 20;
let categoryChartInstance = null;
let allCategoryData = null; // 保存所有分类数据

// 初始化页面状态
function initPageSections() {
    // 页面初始化时的设置
    console.log('页面初始化完成');
}

// 全局函数，确保可以被HTML调用
window.showPage = function(pageName) {
    console.log('切换到页面:', pageName);
    document.querySelectorAll('.page').forEach(page => {
        page.classList.remove('active');
    });
    document.getElementById(pageName + '-page').classList.add('active');
    
    document.querySelectorAll('.sidebar-menu a').forEach(link => {
        link.classList.remove('active');
    });
    event.target.closest('a').classList.add('active');
    
    if (pageName === 'analysis') {
        loadBasicStats();
        loadCategoryAnalysis();
    }
    if (pageName === 'database') {
        loadFavorites();
    }
}

async function loadAuthStatus() {
    const navbarUser = document.getElementById('navbarUser');
    const navbarLogoutLink = document.getElementById('navbarLogoutLink');
    const adminMenuItem = document.getElementById('adminMenuItem');

    try {
        const response = await fetch('/me', { credentials: 'same-origin' });
        const data = await response.json();
        if (data.logged_in) {
            if (navbarUser) navbarUser.innerHTML = `当前用户：<strong>${data.username}</strong>`;
            if (navbarLogoutLink) navbarLogoutLink.style.display = '';
            if (adminMenuItem) adminMenuItem.style.display = data.is_admin ? '' : 'none';
        } else {
            if (navbarUser) navbarUser.textContent = '未登录';
            if (navbarLogoutLink) navbarLogoutLink.style.display = 'none';
            if (adminMenuItem) adminMenuItem.style.display = 'none';
        }
    } catch (e) {
        if (navbarUser) navbarUser.textContent = '状态异常';
        if (adminMenuItem) adminMenuItem.style.display = 'none';
    }
}

async function logoutUser() {
    try {
        const response = await fetch('/logout', { method: 'POST', credentials: 'same-origin' });
        const data = await response.json();
        if (!response.ok || data.error) {
            alert(data.error || '退出失败');
            return;
        }
        window.location.href = '/login';
    } catch (e) {
        alert('退出失败：' + e.message);
    }
}

document.addEventListener('DOMContentLoaded', () => {
    loadAuthStatus();
    initPageSections();
});

async function extractNovels() {
    const url = document.getElementById('categoryUrl').value;
    const limitInput = document.getElementById('extractLimit');
    const limit = limitInput ? parseInt(limitInput.value) || 0 : 0;
    
    if (!url) {
        alert('请输入分类页面URL');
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
            result.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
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
        
        extractedNovelsData = allNovels;
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 请求失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

async function extractCategories() {
    const url = document.getElementById('categoryUrl').value;
    const limitInput = document.getElementById('extractLimit');
    const limit = limitInput ? parseInt(limitInput.value) || 0 : 0;
    
    if (!url) {
        alert('请输入分类页面URL（包含分类导航）');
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
            result.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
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
                        return `
                            <div style="margin-bottom: 18px; padding-bottom: 12px; border-bottom: 1px solid var(--border-color);">
                                <div style="display:flex; justify-content: space-between; align-items:center; gap: 12px;">
                                    <div>
                                        <strong>${categoryName}</strong>
                                        <span style="color: var(--text-secondary); font-size: 12px; margin-left: 8px;">
                                            ${data.page_type === 'homepage' ? '' : '分类: ' + displayCategory + ' | '}总数 ${r.total || 0}，入库 ${r.saved || 0}
                                        </span>
                                    </div>
                                    ${categoryUrl !== '#' ? `
                                        <a class="link" href="${categoryUrl}" target="_blank" style="font-size: 12px;">
                                            <i class="fas fa-external-link-alt"></i> 打开分类
                                        </a>
                                    ` : ''}
                                </div>
                                <div style="margin-top: 10px; max-height: 220px; overflow-y: auto;">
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
                                            ${novels.length > 0 ? novels.map((n, i) => `
                                                <tr style="border-bottom: 1px solid var(--border-color);">
                                                    <td style="padding: 8px;">${i + 1}</td>
                                                    <td style="padding: 8px;"><strong>${n.title}</strong></td>
                                                    <td style="padding: 8px;">${n.category || '-'}</td>
                                                    <td style="padding: 8px;">
                                                        <a href="${n.url}" target="_blank" class="link" style="font-size: 12px; margin-right: 8px;">
                                                            <i class="fas fa-external-link-alt"></i> 访问
                                                        </a>
                                                        ${n.book_id ? `
                                                            <button onclick="toggleFavorite(${n.book_id}, this)" class="btn-favorite" style="font-size: 12px; padding: 4px 8px; border: 1px solid #ddd; background: white; cursor: pointer; border-radius: 4px;">
                                                                <i class="far fa-heart"></i> 收藏
                                                            </button>
                                                        ` : ''}
                                                    </td>
                                                </tr>
                                            `).join('') : `
                                                <tr>
                                                    <td colspan="4" style="padding: 16px; text-align: center; color: var(--text-secondary);">
                                                        ${r.error ? '提取失败: ' + r.error : '暂无数据'}
                                                    </td>
                                                </tr>
                                            `}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        `;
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
                <div class="result-box">
                    <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
                        <thead>
                            <tr style="border-bottom: 2px solid var(--border-color);">
                                <th style="padding: 8px; text-align: left; width: 50px;">#</th>
                                <th style="padding: 8px; text-align: left;">标题</th>
                                <th style="padding: 8px; text-align: left; width: 80px;">分类</th>
                                <th style="padding: 8px; text-align: left; width: 150px;">操作</th>
                            </tr>
                        </thead>
                        <tbody>
                            ${(data.novels || []).map((n, i) => `
                                <tr style="border-bottom: 1px solid var(--border-color);">
                                    <td style="padding: 8px;">${i + 1}</td>
                                    <td style="padding: 8px;"><strong>${n.title}</strong></td>
                                    <td style="padding: 8px;">${n.category || '-'}</td>
                                    <td style="padding: 8px;">
                                        <a href="${n.url}" target="_blank" class="link" style="font-size: 12px; margin-right: 8px;">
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
        }
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 请求失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

function renderNovelsWithFavorite(novels, limit) {
    const displayNovels = limit > 0 ? novels.slice(0, limit) : novels;
    return `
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
                                <a href="${n.url}" target="_blank" class="link" style="font-size: 12px; margin-right: 8px;">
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
}

async function toggleFavorite(bookId, button) {
    try {
        // 检查当前状态
        const checkResp = await fetch(`/favorites/check?book_id=${bookId}`);
        const checkData = await checkResp.json();
        
        if (checkData.is_favorite) {
            // 取消收藏
            const resp = await fetch('/favorites/remove', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId })
            });
            const data = await resp.json();
            if (data.ok) {
                button.innerHTML = '<i class="far fa-heart"></i> 收藏';
                button.style.color = '';
            }
        } else {
            // 添加收藏
            const resp = await fetch('/favorites/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ book_id: bookId })
            });
            const data = await resp.json();
            if (data.ok) {
                button.innerHTML = '<i class="fas fa-heart"></i> 已收藏';
                button.style.color = '#e74c3c';
            }
        }
    } catch (error) {
        alert('操作失败：' + error.message);
    }
}

async function downloadChapters(merge = false) {
    const bookIdInput = document.getElementById('bookId');
    const bookTitleInput = document.getElementById('bookTitle');
    const startChapterInput = document.getElementById('startChapter');
    const endChapterInput = document.getElementById('endChapter');
    const loading = document.getElementById('chapterLoading');
    const result = document.getElementById('chapterResult');
    
    if (!bookIdInput || !startChapterInput || !endChapterInput || !loading || !result) {
        alert('无法找到下载配置元素');
        return;
    }
    
    const bookId = bookIdInput.value.trim();
    const bookTitle = bookTitleInput ? bookTitleInput.value.trim() : '';
    const startChapter = parseInt(startChapterInput.value) || 1;
    const endChapter = parseInt(endChapterInput.value) || 10;
    
    if (!bookId) {
        alert('请输入书籍ID');
        return;
    }
    
    if (startChapter < 1) {
        alert('起始章节必须大于0');
        return;
    }
    
    if (endChapter < startChapter) {
        alert('结束章节不能小于起始章节');
        return;
    }
    
    if (endChapter - startChapter + 1 > 100) {
        alert('一次最多下载100章');
        return;
    }
    
    loading.style.display = 'block';
    result.innerHTML = '';
    
    try {
        // 构建请求参数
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
            result.innerHTML = `
                <div class="error">
                    <i class="fas fa-exclamation-circle"></i> 
                    ${data.error}
                    ${data.traceback ? `<details style="margin-top: 10px; font-size: 12px;"><summary>错误详情</summary><pre style="white-space: pre-wrap; font-size: 11px;">${data.traceback}</pre></details>` : ''}
                </div>
            `;
            return;
        }
        
        if (!data.success) {
            result.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> 下载失败</div>`;
            return;
        }
        
        // 显示成功信息
        let resultHtml = `
            <div class="success">
                <i class="fas fa-check-circle"></i> 
                下载完成！
            </div>
            <div class="result-box" style="margin-top: 16px;">
                <div style="margin-bottom: 12px;">
                    <strong>下载统计：</strong>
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
                        <div style="color: var(--text-secondary); font-size: 12px;">已保存到数据库</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${data.saved_to_db || 0} 章</div>
                    </div>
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
            // 合并文件
            resultHtml += `
                <div style="margin-top: 16px; padding: 12px; background: #f8fafc; border-radius: 8px;">
                    <div style="margin-bottom: 8px;">
                        <strong>合并文件：</strong> ${data.filename || '未知文件名'}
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
            // 分开文件
            if (data.filenames && data.filenames.length > 0) {
                resultHtml += `
                    <div style="margin-top: 16px;">
                        <strong>下载的文件（${data.filenames.length} 个）：</strong>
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
                    <i class="fas fa-info-circle"></i> 
                    章节内容已保存到数据库，书籍ID: ${data.db_book_id ?? data.book_id ?? '未知'}
                </div>
            </div>
        `;
        
        result.innerHTML = resultHtml;
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 下载失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

async function downloadChapterFile(filename) {
    try {
        // 创建下载链接
        const url = `/download_file?filename=${encodeURIComponent(filename)}&dir=chapters`;
        const link = document.createElement('a');
        link.href = url;
        link.style.display = 'none';
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    } catch (error) {
        alert('下载失败：' + error.message);
    }
}

async function loadBasicStats() {
    console.log('加载基础统计...');
}

async function loadCategoryAnalysis() {
    const resultDiv = document.getElementById('categoryAnalysisResult');
    const chartCanvas = document.getElementById('categoryChart');
    const categoryFilter = document.getElementById('categoryFilter');
    const limitInput = document.getElementById('categoryAnalysisLimit');
    
    if (!resultDiv) return;
    
    // 获取用户输入的数量，默认20
    const limit = limitInput ? parseInt(limitInput.value) || 20 : 20;
    
    resultDiv.innerHTML = '<div style="text-align: center; padding: 20px;"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';
    
    try {
        // 然后调用 /analyze/basic 接口获取详细数据
        const response = await fetch(`/analyze/basic?limit=${limit}`);
        const data = await response.json();
        
        if (data.error) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
            return;
        }
        
        // 检查是否是全部分类的数据
        if (data.all_categories) {
            const categories = data.categories || {};
            const categoryNames = Object.keys(categories).sort();
            
            // 更新分类筛选器选项（根据实际加载的数据）
            if (categoryFilter) {
                categoryFilter.innerHTML = '<option value="">全部分类</option>' + 
                    categoryNames.map(cat => `<option value="${cat}">${cat}</option>`).join('');
            }
            
            // 保存数据到全局变量（用于筛选）
            allCategoryData = {
                categories: categoryNames.map(name => ({
                    category: name,
                    book_count: categories[name].total || 0
                })),
                summary: {
                    total_categories: categoryNames.length,
                    total_books: data.total_books || 0
                },
                rawData: categories  // 保存原始数据
            };
            
            // 使用实际加载的数据绘制图表（显示所有分类）
            if (chartCanvas && typeof Chart !== 'undefined') {
                // 准备图表数据 - 显示所有分类，不受limit限制
                const chartCategories = categoryNames.map(name => ({
                    category: name,
                    book_count: categories[name].total || 0,
                    chapter_count: categories[name].books ? 
                        categories[name].books.reduce((sum, book) => sum + (book.chapter_count || 0), 0) : 0
                }));
                drawCategoryChart(chartCategories);
            }
            
            // 直接显示数据
            loadAllCategoriesBooks(limit);
        } else {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 数据格式错误</div>`;
        }
    } catch (error) {
        resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${error.message}</div>`;
    }
}

function filterCategoryAnalysis() {
    const resultDiv = document.getElementById('categoryAnalysisResult');
    const categoryFilter = document.getElementById('categoryFilter');
    const limitInput = document.getElementById('categoryAnalysisLimit');
    
    if (!resultDiv || !allCategoryData) return;
    
    const selectedCategory = categoryFilter ? categoryFilter.value : '';
    const categoryLimit = limitInput ? parseInt(limitInput.value) || 20 : 20;
    
    if (selectedCategory) {
        // 显示单个分类下的书籍
        loadCategoryBooks(selectedCategory, categoryLimit);
        return;
    }
    
    // 显示全部分类
    loadAllCategoriesBooks(categoryLimit);
}

function clearCategoryFilter() {
    const categoryFilter = document.getElementById('categoryFilter');
    if (categoryFilter) {
        categoryFilter.value = '';
        filterCategoryAnalysis();
    }
}

// 绘制分类图表
function drawCategoryChart(categories) {
    const chartCanvas = document.getElementById('categoryChart');
    if (!chartCanvas || typeof Chart === 'undefined') return;
    
    const ctx = chartCanvas.getContext('2d');
    
    // 销毁旧图表
    if (categoryChartInstance) {
        categoryChartInstance.destroy();
    }
    
    // 准备数据
    const labels = categories.map(c => c.category);
    const bookCounts = categories.map(c => c.book_count);
    const chapterCounts = categories.map(c => c.chapter_count || 0);
    
    // 创建新图表
    categoryChartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: '书籍数量',
                    data: bookCounts,
                    backgroundColor: 'rgba(54, 162, 235, 0.6)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 1
                },
                {
                    label: '章节数量',
                    data: chapterCounts,
                    backgroundColor: 'rgba(255, 99, 132, 0.6)',
                    borderColor: 'rgba(255, 99, 132, 1)',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: {
                        callback: function(value) {
                            if (value >= 10000) {
                                return (value / 10000).toFixed(1) + '万';
                            }
                            return value;
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                title: {
                    display: true,
                    text: '各分类书籍和章节数量统计',
                    font: {
                        size: 16
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            let label = context.dataset.label || '';
                            if (label) {
                                label += ': ';
                            }
                            if (context.parsed.y !== null) {
                                if (context.parsed.y >= 10000) {
                                    label += (context.parsed.y / 10000).toFixed(1) + '万';
                                } else {
                                    label += context.parsed.y;
                                }
                            }
                            return label;
                        }
                    }
                }
            }
        }
    });
}

async function loadAllCategoriesBooks(limit) {
    const resultDiv = document.getElementById('categoryAnalysisResult');
    
    // 如果已经有数据，直接使用
    if (allCategoryData && allCategoryData.rawData) {
        const categories = allCategoryData.rawData;
        const totalBooks = allCategoryData.summary.total_books || 0;
        const totalCategories = Object.keys(categories).length;
        
        // 显示汇总信息
        let html = `
            <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
                <strong>全部分类</strong>
            </div>
            <div style="margin-bottom: 20px; padding: 16px; background: #f8fafc; border-radius: 8px;">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 16px;">
                    <div>
                        <div style="color: var(--text-secondary); font-size: 12px;">分类总数</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${totalCategories}</div>
                    </div>
                    <div>
                        <div style="color: var(--text-secondary); font-size: 12px;">提取书籍</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${totalBooks}</div>
                    </div>
                </div>
            </div>
        `;
        
        // 显示每个分类的书籍（章节列表样式）
        for (const [catName, catData] of Object.entries(categories)) {
            const books = catData.books || [];
            
            // 计算分类统计
            const totalChapters = books.reduce((sum, book) => sum + (parseInt(book.chapter_count) || 0), 0);
            const totalWords = books.reduce((sum, book) => sum + (parseInt(book.word_count) || 0), 0);
            const completedBooks = books.filter(book => book.status && book.status.includes('完本')).length;
            const ongoingBooks = books.filter(book => book.status && book.status.includes('连载')).length;
            
            html += `
                <div style="margin-bottom: 24px; padding: 16px; background: #f0f8ff; border: 1px solid #b3d9ff; border-radius: 8px;">
                    <!-- 分类标题 -->
                    <div style="text-align: center; padding: 8px 0; margin-bottom: 12px; background: #e6f3ff; border-radius: 4px;">
                        <h3 style="margin: 0; color: #1976d2; font-size: 16px;">${catName}</h3>
                        <div style="font-size: 12px; color: #666; margin-top: 4px;">
                            ${books.length}本书 | ${(totalWords / 10000).toFixed(1)}万字 | ${ongoingBooks}连载 ${completedBooks}完本
                        </div>
                    </div>
                    
                    <!-- 书籍列表（三列布局，类似章节列表） -->
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px 16px; font-size: 13px;">
                        ${books.map((book, index) => `
                            <div style="padding: 4px 0; border-bottom: 1px dotted #ccc;">
                                <a href="${book.source_url || '#'}" target="_blank" 
                                   style="color: #1976d2; text-decoration: underline; text-decoration-style: solid;">
                                    ${book.title || '未知书名'}
                                </a>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }
        
        resultDiv.innerHTML = html;
        return;
    }
    
    // 如果没有数据，重新加载
    resultDiv.innerHTML = `
        <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
            <strong>全部分类</strong>
        </div>
        <div style="text-align: center; padding: 40px;">
            <i class="fas fa-spinner fa-spin"></i> 加载中...
        </div>
    `;
    
    try {
        const response = await fetch(`/analyze/basic?limit=${limit}`);
        const data = await response.json();
        
        if (data.error) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${data.error}</div>`;
            return;
        }
        
        if (!data.all_categories) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 数据格式错误</div>`;
            return;
        }
        
        const categories = data.categories || {};
        
        // 计算总统计
        let totalBooks = data.total_books || 0;
        let totalCategories = Object.keys(categories).length;
        
        // 显示汇总信息
        let html = `
            <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
                <strong>全部分类</strong>
            </div>
            <div style="margin-bottom: 20px; padding: 16px; background: #f8fafc; border-radius: 8px;">
                <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 16px;">
                    <div>
                        <div style="color: var(--text-secondary); font-size: 12px;">分类总数</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${totalCategories}</div>
                    </div>
                    <div>
                        <div style="color: var(--text-secondary); font-size: 12px;">提取书籍</div>
                        <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${totalBooks}</div>
                    </div>
                </div>
            </div>
        `;
        
        // 显示每个分类的书籍（章节列表样式）
        for (const [catName, catData] of Object.entries(categories)) {
            const books = catData.books || [];
            
            // 计算分类统计
            const totalChapters = books.reduce((sum, book) => sum + (parseInt(book.chapter_count) || 0), 0);
            const totalWords = books.reduce((sum, book) => sum + (parseInt(book.word_count) || 0), 0);
            const completedBooks = books.filter(book => book.status && book.status.includes('完本')).length;
            const ongoingBooks = books.filter(book => book.status && book.status.includes('连载')).length;
            
            html += `
                <div style="margin-bottom: 24px; padding: 16px; background: #f0f8ff; border: 1px solid #b3d9ff; border-radius: 8px;">
                    <!-- 分类标题 -->
                    <div style="text-align: center; padding: 8px 0; margin-bottom: 12px; background: #e6f3ff; border-radius: 4px;">
                        <h3 style="margin: 0; color: #1976d2; font-size: 16px;">${catName}</h3>
                        <div style="font-size: 12px; color: #666; margin-top: 4px;">
                            ${books.length}本书 | ${(totalWords / 10000).toFixed(1)}万字 | ${ongoingBooks}连载 ${completedBooks}完本
                        </div>
                    </div>
                    
                    <!-- 书籍列表（三列布局，类似章节列表） -->
                    <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px 16px; font-size: 13px;">
                        ${books.map((book, index) => `
                            <div style="padding: 4px 0; border-bottom: 1px dotted #ccc;">
                                <a href="${book.source_url || '#'}" target="_blank" 
                                   style="color: #1976d2; text-decoration: underline; text-decoration-style: solid;">
                                    ${book.title || '未知书名'}
                                </a>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }
        
        resultDiv.innerHTML = html;
        
    } catch (error) {
        resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${error.message}</div>`;
    }
}

async function loadCategoryBooks(category, limit) {
    const resultDiv = document.getElementById('categoryAnalysisResult');
    
    resultDiv.innerHTML = `
        <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
            <strong>当前分类：</strong> ${category}
        </div>
        <div style="text-align: center; padding: 40px;">
            <i class="fas fa-spinner fa-spin"></i> 加载中...
        </div>
    `;
    
    try {
        const response = await fetch(`/analyze/basic?category=${encodeURIComponent(category)}&limit=${limit}`);
        const data = await response.json();
        
        if (data.error) {
            resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${data.error}</div>`;
            return;
        }
        
        const books = data.books || [];
        
        if (books.length === 0) {
            resultDiv.innerHTML = `
                <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
                    <strong>当前分类：</strong> ${category}
                    <span style="color: var(--text-secondary); font-size: 12px; margin-left: 12px;">
                        暂无书籍
                    </span>
                </div>
                <div style="text-align: center; padding: 40px; color: var(--text-secondary);">
                    <i class="fas fa-book" style="font-size: 48px; margin-bottom: 16px; opacity: 0.3;"></i>
                    <div>该分类下暂无书籍</div>
                </div>
            `;
            return;
        }
        
        // 计算统计信息
        const totalChapters = books.reduce((sum, book) => sum + (parseInt(book.chapter_count) || 0), 0);
        const totalWords = books.reduce((sum, book) => sum + (parseInt(book.word_count) || 0), 0);
        const completedBooks = books.filter(book => book.status && book.status.includes('完本')).length;
        const ongoingBooks = books.filter(book => book.status && book.status.includes('连载')).length;
        
        // 提取书籍列表（章节列表样式）
        resultDiv.innerHTML = `
            <div style="margin-bottom: 16px; padding: 12px; background: #e3f2fd; border-left: 4px solid var(--primary-color); border-radius: 4px;">
                <strong>当前分类：</strong> ${category}
            </div>
            
            <div style="padding: 16px; background: #f0f8ff; border: 1px solid #b3d9ff; border-radius: 8px;">
                <!-- 分类标题 -->
                <div style="text-align: center; padding: 8px 0; margin-bottom: 12px; background: #e6f3ff; border-radius: 4px;">
                    <h3 style="margin: 0; color: #1976d2; font-size: 16px;">${category}</h3>
                    <div style="font-size: 12px; color: #666; margin-top: 4px;">
                        ${books.length}本书 | ${(totalWords / 10000).toFixed(1)}万字 | ${ongoingBooks}连载 ${completedBooks}完本
                    </div>
                </div>
                
                <!-- 书籍列表（三列布局，类似章节列表） -->
                <div style="display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px 16px; font-size: 13px;">
                    ${books.map((book, index) => `
                        <div style="padding: 4px 0; border-bottom: 1px dotted #ccc;">
                            <a href="${book.source_url || '#'}" target="_blank" 
                               style="color: #1976d2; text-decoration: underline; text-decoration-style: solid;">
                                ${book.title || '未知书名'}
                            </a>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
        
    } catch (error) {
        resultDiv.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${error.message}</div>`;
    }
}

let favoriteSearchKeyword = '';

async function loadFavorites() {
    const container = document.getElementById('favoritesListContainer');
    if (!container) return;
    
    container.innerHTML = '<div style="text-align: center; padding: 20px;"><i class="fas fa-spinner fa-spin"></i> 加载中...</div>';
    
    try {
        const response = await fetch('/api/favorites');
        const data = await response.json();
        
        if (data.error) {
            container.innerHTML = `<div class="error"><i class="fas fa-exclamation-circle"></i> ${data.error}</div>`;
            return;
        }
        
        let favorites = data.favorites || [];
        
        // 应用搜索过滤
        if (favoriteSearchKeyword) {
            const keyword = favoriteSearchKeyword.toLowerCase();
            favorites = favorites.filter(f => 
                (f.title && f.title.toLowerCase().includes(keyword)) ||
                (f.author && f.author.toLowerCase().includes(keyword)) ||
                (f.category && f.category.toLowerCase().includes(keyword))
            );
        }
        
        if (favorites.length === 0) {
            container.innerHTML = `
                <div style="text-align: center; padding: 40px; color: var(--text-secondary);">
                    <i class="fas fa-heart" style="font-size: 48px; margin-bottom: 16px; opacity: 0.3;"></i>
                    <p style="font-size: 16px;">${favoriteSearchKeyword ? '没有找到匹配的收藏' : '暂无收藏，快去添加一些吧！'}</p>
                </div>
            `;
            return;
        }
        
        const totalChapters = favorites.reduce((sum, f) => sum + (Number(f.chapter_count) || 0), 0);
        const totalWords = favorites.reduce((sum, f) => sum + (Number(f.word_count) || Number(f.total_chars) || 0), 0);
        container.innerHTML = `
            <div class="result-box">
                <div style="margin-bottom: 12px; color: var(--text-secondary); font-size: 14px;">
                    共找到 <strong>${favorites.length}</strong> 本收藏 · 总章节 <strong>${totalChapters}</strong> · 总字数 <strong>${totalWords >= 10000 ? (totalWords / 10000).toFixed(1) + '万' : totalWords}</strong>
                </div>
                <table style="width: 100%; border-collapse: collapse; font-size: 13px;">
                    <thead style="position: sticky; top: 0; background: white;">
                        <tr style="border-bottom: 2px solid var(--border-color);">
                            <th style="padding: 8px; text-align: left; width: 50px;">#</th>
                            <th style="padding: 8px; text-align: left;">标题</th>
                            <th style="padding: 8px; text-align: left; width: 100px;">作者</th>
                            <th style="padding: 8px; text-align: left; width: 80px;">分类</th>
                            <th style="padding: 8px; text-align: left; width: 70px;">章节</th>
                            <th style="padding: 8px; text-align: left; width: 80px;">字数</th>
                            <th style="padding: 8px; text-align: left; width: 80px;">状态</th>
                            <th style="padding: 8px; text-align: left; width: 200px;">操作</th>
                        </tr>
                    </thead>
                    <tbody>
                        ${favorites.map((f, i) => `
                            <tr style="border-bottom: 1px solid var(--border-color);">
                                <td style="padding: 8px;">${i + 1}</td>
                                <td style="padding: 8px;"><strong>${f.title || '-'}</strong></td>
                                <td style="padding: 8px;">${f.author || '-'}</td>
                                <td style="padding: 8px;">${f.category || '-'}</td>
                                <td style="padding: 8px;">${Number(f.chapter_count) || 0}</td>
                                <td style="padding: 8px;">${(Number(f.word_count) || Number(f.total_chars) || 0) >= 10000 ? ((Number(f.word_count) || Number(f.total_chars)) / 10000).toFixed(1) + '万' : (Number(f.word_count) || Number(f.total_chars) || 0)}</td>
                                <td style="padding: 8px;">${f.status || '-'}</td>
                                <td style="padding: 8px;">
                                    ${f.source_url ? `
                                        <a href="${f.source_url}" target="_blank" class="link" style="font-size: 12px; margin-right: 8px;">
                                            <i class="fas fa-external-link-alt"></i> 访问
                                        </a>
                                    ` : ''}
                                    <button onclick="removeFavorite(${f.id}, this)" class="btn-favorite" style="font-size: 12px; padding: 4px 8px; border: 1px solid #ddd; background: white; cursor: pointer; border-radius: 4px; color: #e74c3c;">
                                        <i class="fas fa-heart-broken"></i> 取消收藏
                                    </button>
                                </td>
                            </tr>
                        `).join('')}
                    </tbody>
                </table>
            </div>
        `;
    } catch (error) {
        container.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 加载失败：${error.message}</div>`;
    }
}

async function removeFavorite(bookId, button) {
    if (!confirm('确定要取消收藏吗？')) {
        return;
    }
    
    try {
        const resp = await fetch('/api/favorites/remove', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ book_id: bookId })
        });
        const data = await resp.json();
        
        if (data.success || data.ok) {
            loadFavorites();
        } else {
            alert('取消收藏失败：' + (data.error || '未知错误'));
        }
    } catch (error) {
        alert('操作失败：' + error.message);
    }
}

async function searchFavorites() {
    const keywordInput = document.getElementById('favoriteSearchKeyword');
    if (keywordInput) {
        favoriteSearchKeyword = keywordInput.value.trim();
        loadFavorites();
    }
}

function clearFavoriteSearch() {
    const keywordInput = document.getElementById('favoriteSearchKeyword');
    if (keywordInput) {
        keywordInput.value = '';
        favoriteSearchKeyword = '';
        loadFavorites();
    }
}

async function exportData(format) {
    const scopeSelect = document.getElementById('exportScope');
    const limitInput = document.getElementById('exportLimit');
    
    if (!scopeSelect || !limitInput) {
        alert('无法找到导出配置元素');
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
        alert('请至少选择一个导出字段');
        return;
    }
    
    // 构建URL参数
    const params = new URLSearchParams({
        format: format,
        scope: scope,
        fields: fields.join(','),
        limit: limit.toString()
    });
    
    // 创建下载链接
    const url = `/export/books?${params.toString()}`;
    
    // 使用隐藏的a标签触发下载
    const link = document.createElement('a');
    link.href = url;
    link.style.display = 'none';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

async function analyzeBook() {
    const input = document.getElementById('analyzeBookInput');
    const loading = document.getElementById('analyzeBookLoading');
    const result = document.getElementById('analyzeBookResult');
    
    if (!input || !loading || !result) {
        alert('无法找到分析元素');
        return;
    }
    
    const query = input.value.trim();
    if (!query) {
        alert('请输入书名或书籍ID');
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
        
        const book = data.book || {};
        const stats = data.stats || {};
        const distribution = stats.distribution || {};
        
        // 检查是否已收藏
        let isFavorite = false;
        if (book.id) {
            try {
                const favCheck = await fetch(`/favorites/check?book_id=${book.id}`);
                const favData = await favCheck.json();
                isFavorite = favData.is_favorite || false;
            } catch (e) {
                // 忽略收藏检查错误
            }
        }
        
        result.innerHTML = `
            <div class="result-box">
                <div style="margin-bottom: 20px; padding: 16px; background: #f8fafc; border-radius: 8px;">
                    <h3 style="margin: 0 0 12px 0; color: var(--primary-color);">
                        <i class="fas fa-book"></i> ${book.title || '未知书名'}
                    </h3>
                    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 12px; font-size: 13px;">
                        ${book.author ? `<div><strong>作者：</strong>${book.author}</div>` : ''}
                        ${book.category ? `<div><strong>分类：</strong>${book.category}</div>` : ''}
                        ${book.status ? `<div><strong>状态：</strong>${book.status}</div>` : ''}
                        ${book.word_count ? `<div><strong>字数：</strong>${book.word_count}</div>` : ''}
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
                            <button onclick="toggleFavorite(${book.id}, this)" class="btn-favorite" style="font-size: 12px; padding: 4px 8px; border: 1px solid #ddd; background: white; cursor: pointer; border-radius: 4px; ${isFavorite ? 'color: #e74c3c;' : ''}">
                                <i class="${isFavorite ? 'fas' : 'far'} fa-heart"></i> ${isFavorite ? '已收藏' : '收藏'}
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
                            <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${(stats.total_chars || 0).toLocaleString()}</div>
                        </div>
                        <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                            <div style="color: var(--text-secondary); font-size: 12px;">平均字数/章</div>
                            <div style="font-size: 24px; font-weight: bold; color: var(--primary-color);">${(stats.avg_chars_per_chapter || 0).toLocaleString()}</div>
                        </div>
                        <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                            <div style="color: var(--text-secondary); font-size: 12px;">最长章节</div>
                            <div style="font-size: 18px; font-weight: bold; color: var(--primary-color);">${(stats.max_chars || 0).toLocaleString()}</div>
                        </div>
                        <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                            <div style="color: var(--text-secondary); font-size: 12px;">最短章节</div>
                            <div style="font-size: 18px; font-weight: bold; color: var(--primary-color);">${(stats.min_chars || 0).toLocaleString()}</div>
                        </div>
                    </div>
                </div>
                
                ${stats.longest_chapter || stats.shortest_chapter ? `
                    <div style="margin-bottom: 20px;">
                        <h4 style="margin: 0 0 12px 0;"><i class="fas fa-list"></i> 章节信息</h4>
                        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 12px;">
                            ${stats.longest_chapter ? `
                                <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                                    <div style="color: var(--text-secondary); font-size: 12px; margin-bottom: 4px;">最长章节</div>
                                    <div style="font-weight: bold; margin-bottom: 4px;">${stats.longest_chapter.title || '未知'}</div>
                                    <div style="color: var(--primary-color);">${(stats.longest_chapter.char_count || 0).toLocaleString()} 字</div>
                                </div>
                            ` : ''}
                            ${stats.shortest_chapter ? `
                                <div style="padding: 12px; background: white; border: 1px solid var(--border-color); border-radius: 8px;">
                                    <div style="color: var(--text-secondary); font-size: 12px; margin-bottom: 4px;">最短章节</div>
                                    <div style="font-weight: bold; margin-bottom: 4px;">${stats.shortest_chapter.title || '未知'}</div>
                                    <div style="color: var(--primary-color);">${(stats.shortest_chapter.char_count || 0).toLocaleString()} 字</div>
                                </div>
                            ` : ''}
                        </div>
                    </div>
                ` : ''}
                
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
    } catch (error) {
        result.innerHTML = `<div class="error"><i class="fas fa-times-circle"></i> 分析失败：${error.message}</div>`;
    } finally {
        loading.style.display = 'none';
    }
}

// ==================== 刷新模块函数 ====================

// 刷新提取小说信息模块
function resetExtractModule() {
    // 清空输入框
    const urlInput = document.getElementById('categoryUrl');
    const limitInput = document.getElementById('extractLimit');
    
    if (urlInput) urlInput.value = '';
    if (limitInput) limitInput.value = '100';
    
    // 清空结果显示
    const result = document.getElementById('crawlResult');
    if (result) result.innerHTML = '';
    
    // 隐藏加载动画
    const loading = document.getElementById('crawlLoading');
    if (loading) loading.style.display = 'none';
    
    // 清空全局数据
    extractedNovelsData = [];
}

// 刷新章节下载模块
function resetChapterModule() {
    // 清空输入框
    const bookTitleInput = document.getElementById('bookTitle');
    const bookIdInput = document.getElementById('bookId');
    const startChapterInput = document.getElementById('startChapter');
    const endChapterInput = document.getElementById('endChapter');
    
    if (bookTitleInput) bookTitleInput.value = '';
    if (bookIdInput) bookIdInput.value = '';
    if (startChapterInput) startChapterInput.value = '1';
    if (endChapterInput) endChapterInput.value = '10';
    
    // 清空结果显示
    const result = document.getElementById('chapterResult');
    if (result) result.innerHTML = '';
    
    // 隐藏加载动画
    const loading = document.getElementById('chapterLoading');
    if (loading) loading.style.display = 'none';
}

// 刷新单本小说分析模块
function resetAnalyzeBookModule() {
    // 清空输入框
    const input = document.getElementById('analyzeBookInput');
    if (input) input.value = '';
    
    // 清空结果显示
    const result = document.getElementById('analyzeBookResult');
    if (result) result.innerHTML = '';
    
    // 隐藏加载动画
    const loading = document.getElementById('analyzeBookLoading');
    if (loading) loading.style.display = 'none';
}

// 刷新分类统计分析模块
function resetCategoryAnalysisModule() {
    // 清空筛选器
    const categoryFilter = document.getElementById('categoryFilter');
    if (categoryFilter) {
        categoryFilter.innerHTML = '<option value="">全部分类</option>';
        categoryFilter.value = '';
    }
    
    // 重置提取数量输入框
    const limitInput = document.getElementById('categoryAnalysisLimit');
    if (limitInput) limitInput.value = '20';
    
    // 清空结果显示
    const result = document.getElementById('categoryAnalysisResult');
    if (result) result.innerHTML = '';
    
    // 清空图表
    if (categoryChartInstance) {
        categoryChartInstance.destroy();
        categoryChartInstance = null;
    }
    
    // 清空全局数据
    allCategoryData = null;
    
    // 重新加载数据
    loadCategoryAnalysis();
}

// 刷新数据导出模块
function resetExportModule() {
    // 重置选择框
    const scopeSelect = document.getElementById('exportScope');
    const limitInput = document.getElementById('exportLimit');
    
    if (scopeSelect) scopeSelect.value = 'all';
    if (limitInput) limitInput.value = '0';
    
    // 重置所有复选框为选中状态
    const checkboxes = [
        'exportField_title',
        'exportField_author',
        'exportField_category',
        'exportField_status',
        'exportField_word_count',
        'exportField_last_update',
        'exportField_latest_chapter',
        'exportField_source_url'
    ];
    
    checkboxes.forEach(id => {
        const checkbox = document.getElementById(id);
        if (checkbox) checkbox.checked = true;
    });
}
