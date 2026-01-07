/**
 * Text to Image AI Agent - Frontend JavaScript
 * Handles user interactions and API communication
 */

// ==================== STATE ====================
let currentImageFilename = null;
let currentImageBase64 = null;
let isGenerating = false;

// ==================== DOM ELEMENTS ====================
const promptInput = document.getElementById('prompt');
const generateBtn = document.getElementById('generate-btn');
const resultSection = document.getElementById('result-section');
const loadingEl = document.getElementById('loading');
const errorMessage = document.getElementById('error-message');
const errorText = document.getElementById('error-text');
const imageResult = document.getElementById('image-result');
const generatedImage = document.getElementById('generated-image');
const usedPrompt = document.getElementById('used-prompt');
const usedProvider = document.getElementById('used-provider');
const charCount = document.getElementById('char-count');
const providerSelect = document.getElementById('provider');
const providerHint = document.getElementById('provider-hint');

// ==================== INITIALIZATION ====================
document.addEventListener('DOMContentLoaded', () => {
    // Character count
    promptInput.addEventListener('input', updateCharCount);
    
    // Provider change hint
    providerSelect.addEventListener('change', updateProviderHint);
    
    // Keyboard shortcuts
    promptInput.addEventListener('keydown', handleKeydown);
    
    // Auto-resize textarea
    promptInput.addEventListener('input', autoResize);
    
    // Initial updates
    updateCharCount();
    updateProviderHint();
});

// ==================== UI FUNCTIONS ====================

/**
 * Update character count display
 */
function updateCharCount() {
    const count = promptInput.value.length;
    charCount.textContent = count;
    
    if (count > 900) {
        charCount.style.color = '#ef4444';
    } else if (count > 700) {
        charCount.style.color = '#f59e0b';
    } else {
        charCount.style.color = '';
    }
}

/**
 * Update provider hint based on selection
 */
function updateProviderHint() {
    const provider = providerSelect.value;
    
    if (provider === 'pollinations') {
        providerHint.textContent = '✓ Free service - No API key required';
        providerHint.style.color = '#22c55e';
    } else {
        providerHint.textContent = '⚠ Requires HUGGINGFACE_API_KEY environment variable';
        providerHint.style.color = '#f59e0b';
    }
}

/**
 * Auto-resize textarea based on content
 */
function autoResize() {
    promptInput.style.height = 'auto';
    promptInput.style.height = Math.min(promptInput.scrollHeight, 300) + 'px';
}

/**
 * Handle keyboard shortcuts
 */
function handleKeydown(e) {
    if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        generateImage();
    }
}

/**
 * Toggle advanced options visibility
 */
function toggleOptions() {
    const options = document.getElementById('advanced-options');
    const toggle = document.querySelector('.options-toggle');
    
    options.classList.toggle('show');
    toggle.classList.toggle('active');
}

/**
 * Set dimension preset
 */
function setPreset(width, height) {
    document.getElementById('width').value = width;
    document.getElementById('height').value = height;
    
    // Visual feedback
    const buttons = document.querySelectorAll('.preset-btn');
    buttons.forEach(btn => btn.style.borderColor = '');
    event.target.style.borderColor = 'var(--primary-color)';
}

/**
 * Use an example prompt
 */
function useExample(element) {
    const promptText = element.querySelector('p').textContent;
    promptInput.value = promptText;
    updateCharCount();
    autoResize();
    
    // Scroll to input and focus
    promptInput.scrollIntoView({ behavior: 'smooth', block: 'center' });
    promptInput.focus();
    
    // Visual feedback
    element.style.transform = 'scale(0.98)';
    setTimeout(() => {
        element.style.transform = '';
    }, 150);
}

/**
 * Show loading state
 */
function showLoading() {
    resultSection.classList.add('show');
    loadingEl.classList.add('show');
    errorMessage.classList.remove('show');
    imageResult.classList.remove('show');
    
    // Scroll to result section
    resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

/**
 * Hide loading state
 */
function hideLoading() {
    loadingEl.classList.remove('show');
}

/**
 * Show error message
 */
function showError(message) {
    hideLoading();
    errorText.textContent = message;
    errorMessage.classList.add('show');
    imageResult.classList.remove('show');
}

/**
 * Hide error message
 */
function hideError() {
    errorMessage.classList.remove('show');
    resultSection.classList.remove('show');
}

/**
 * Show generated image
 */
function showImage(base64, prompt, provider, filename) {
    hideLoading();
    errorMessage.classList.remove('show');
    
    generatedImage.src = `data:image/png;base64,${base64}`;
    usedPrompt.textContent = prompt;
    usedProvider.textContent = provider === 'huggingface' ? '🤗 Hugging Face' : '🆓 Pollinations AI';
    
    currentImageFilename = filename;
    currentImageBase64 = base64;
    
    imageResult.classList.add('show');
}

// ==================== API FUNCTIONS ====================

/**
 * Generate image from prompt
 */
async function generateImage() {
    const prompt = promptInput.value.trim();
    
    // Validation
    if (!prompt) {
        alert('Please enter a prompt to generate an image.');
        promptInput.focus();
        return;
    }
    
    if (prompt.length > 1000) {
        alert('Prompt is too long. Please keep it under 1000 characters.');
        return;
    }
    
    if (isGenerating) {
        return;
    }
    
    // Get options
    const provider = document.getElementById('provider').value;
    const width = parseInt(document.getElementById('width').value);
    const height = parseInt(document.getElementById('height').value);
    
    // Update UI state
    isGenerating = true;
    generateBtn.disabled = true;
    generateBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
    showLoading();
    
    try {
        const response = await fetch('/generate', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                prompt: prompt,
                provider: provider,
                width: width,
                height: height
            })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            throw new Error(data.error || 'Failed to generate image');
        }
        
        if (data.success) {
            showImage(
                data.data.base64,
                data.data.prompt,
                data.data.provider,
                data.data.filename
            );
        } else {
            throw new Error(data.error || 'Unknown error occurred');
        }
        
    } catch (error) {
        console.error('Error:', error);
        showError(error.message || 'Failed to generate image. Please try again.');
    } finally {
        isGenerating = false;
        generateBtn.disabled = false;
        generateBtn.innerHTML = '<i class="fas fa-wand-magic-sparkles"></i> <span>Generate Image</span>';
    }
}

/**
 * Download the generated image
 */
function downloadImage() {
    if (currentImageFilename) {
        // Create a temporary link and trigger download
        const link = document.createElement('a');
        link.href = `/download/${currentImageFilename}`;
        link.download = currentImageFilename;
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
    }
}

/**
 * Copy image to clipboard
 */
async function copyImage() {
    if (!currentImageBase64) {
        alert('No image to copy');
        return;
    }
    
    try {
        // Convert base64 to blob
        const response = await fetch(`data:image/png;base64,${currentImageBase64}`);
        const blob = await response.blob();
        
        // Copy to clipboard
        await navigator.clipboard.write([
            new ClipboardItem({ 'image/png': blob })
        ]);
        
        // Visual feedback
        const copyBtn = document.querySelector('.copy-btn');
        const originalText = copyBtn.innerHTML;
        copyBtn.innerHTML = '<i class="fas fa-check"></i> Copied!';
        copyBtn.style.background = 'var(--success)';
        copyBtn.style.color = 'white';
        copyBtn.style.borderColor = 'var(--success)';
        
        setTimeout(() => {
            copyBtn.innerHTML = originalText;
            copyBtn.style.background = '';
            copyBtn.style.color = '';
            copyBtn.style.borderColor = '';
        }, 2000);
        
    } catch (error) {
        console.error('Failed to copy:', error);
        alert('Failed to copy image. Your browser may not support this feature.');
    }
}

/**
 * Reset to generate a new image
 */
function generateNew() {
    promptInput.value = '';
    promptInput.focus();
    resultSection.classList.remove('show');
    currentImageFilename = null;
    currentImageBase64 = null;
    updateCharCount();
    
    // Reset textarea height
    promptInput.style.height = '';
    
    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });
}

// ==================== GLOBAL KEYBOARD SHORTCUTS ====================
document.addEventListener('keydown', (e) => {
    // Escape to close result
    if (e.key === 'Escape' && resultSection.classList.contains('show')) {
        if (!isGenerating) {
            resultSection.classList.remove('show');
        }
    }
});