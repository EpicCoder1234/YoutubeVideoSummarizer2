document.addEventListener('DOMContentLoaded', () => {
    // Elements
    const summarizeForm = document.getElementById('summarize-form');
    const summarizeBtn = document.getElementById('summarize-btn');
    const youtubeUrlInput = document.getElementById('youtube-url');
    const loadingIndicator = document.getElementById('loading-indicator');
    const errorMessage = document.getElementById('error-message');
    
    const resultsSection = document.getElementById('results-section');
    const summaryContent = document.getElementById('summary-content');
    
    const chatForm = document.getElementById('chat-form');
    const chatInput = document.getElementById('chat-input');
    const chatSubmitBtn = document.getElementById('chat-submit');
    const chatHistory = document.getElementById('chat-history');

    // State
    let currentSessionId = null;

    // Summarize functionality
    summarizeForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const url = youtubeUrlInput.value.trim();
        if (!url) return;

        // UI Reset
        errorMessage.classList.add('hidden');
        resultsSection.classList.add('hidden');
        loadingIndicator.classList.remove('hidden');
        summarizeBtn.disabled = true;

        try {
            const response = await fetch('/api/summarize', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ url })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Something went wrong');
            }

            // Success
            currentSessionId = data.session_id;
            
            // Render markdown to HTML
            summaryContent.innerHTML = marked.parse(data.summary);
            
            // Show results
            resultsSection.classList.remove('hidden');
            
            // Scroll to results
            resultsSection.scrollIntoView({ behavior: 'smooth', block: 'start' });

        } catch (error) {
            errorMessage.textContent = error.message;
            errorMessage.classList.remove('hidden');
        } finally {
            loadingIndicator.classList.add('hidden');
            summarizeBtn.disabled = false;
        }
    });

    // Chat functionality
    chatForm.addEventListener('submit', async (e) => {
        e.preventDefault();

        const message = chatInput.value.trim();
        if (!message || !currentSessionId) return;

        // Add user message to UI
        addChatMessage('user', message);
        chatInput.value = '';
        chatInput.disabled = true;
        chatSubmitBtn.disabled = true;

        // Temporary loading message
        const loadingMsgId = addChatMessage('system', '<div class="spinner" style="width: 16px; height: 16px; border-width: 2px;"></div>');

        try {
            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ 
                    session_id: currentSessionId,
                    message: message 
                })
            });

            const data = await response.json();

            // Remove loading message
            document.getElementById(loadingMsgId)?.remove();

            if (!response.ok) {
                throw new Error(data.error || 'Chat request failed');
            }

            // Add system reply (parsed markdown)
            addChatMessage('system', marked.parse(data.response));

        } catch (error) {
            document.getElementById(loadingMsgId)?.remove();
            addChatMessage('system', `<span style="color: var(--error)">Error: ${error.message}</span>`);
        } finally {
            chatInput.disabled = false;
            chatSubmitBtn.disabled = false;
            chatInput.focus();
        }
    });

    // Helper: Add chat message to history
    function addChatMessage(role, content) {
        const msgDiv = document.createElement('div');
        msgDiv.className = `chat-message ${role}`;
        
        const contentDiv = document.createElement('div');
        contentDiv.className = 'message-content';
        
        // Use innerHTML because content might be parsed markdown
        if (role === 'user') {
            contentDiv.textContent = content; // pure text for user input for safety
        } else {
            contentDiv.innerHTML = content; // system can return HTML from marked.js
        }
        
        msgDiv.appendChild(contentDiv);
        
        const id = 'msg-' + Date.now();
        msgDiv.id = id;
        
        chatHistory.appendChild(msgDiv);
        
        // Auto scroll
        chatHistory.scrollTop = chatHistory.scrollHeight;
        
        return id;
    }
});
