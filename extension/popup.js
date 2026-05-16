let currentVideoId = null;
let chatHistory = []; // Stores strings like "User: ..." and "AI: ..."

// Check if video is already indexed when popup opens
window.onload = async () => {
    let [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab && tab.url.includes("youtube.com/watch")) {
        try {
            const response = await fetch('http://localhost:5000/process_video', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ url: tab.url, check_only: true })
            });
            const data = await response.json();
            if (data.status === "already_indexed") {
                currentVideoId = data.video_id;
                document.getElementById('status').innerText = "Video Indexed!";
                document.getElementById('chatSection').style.display = 'block';
                document.getElementById('indexBtn').style.display = 'none';
            }
        } catch (err) {
            console.log("Server not reachable on startup");
        }
    }
};

document.getElementById('indexBtn').addEventListener('click', async () => {
    const status = document.getElementById('status');
    const indexBtn = document.getElementById('indexBtn');

    // Get current tab URL
    let [tab] = await chrome.tabs.query({ active: true, currentWindow: true });

    if (!tab.url.includes("youtube.com/watch")) {
        status.innerText = "Please open a YouTube video!";
        return;
    }

    status.innerText = "Indexing video... please wait.";
    indexBtn.disabled = true;

    try {
        const response = await fetch('http://localhost:5000/process_video', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ url: tab.url })
        });
        const data = await response.json();

        if (data.video_id) {
            currentVideoId = data.video_id;
            status.innerText = "Video Indexed!";
            document.getElementById('chatSection').style.display = 'block';
            indexBtn.style.display = 'none';
        } else {
            status.innerText = "Error: " + data.error;
            indexBtn.disabled = false;
        }
    } catch (err) {
        status.innerText = "Server not running! Start server.py";
        indexBtn.disabled = false;
    }
});

document.getElementById('sendBtn').addEventListener('click', sendQuestion);
document.getElementById('userInput').addEventListener('keypress', (e) => {
    if (e.key === 'Enter') sendQuestion();
});

async function sendQuestion() {
    const input = document.getElementById('userInput');
    const question = input.value.trim();
    if (!question || !currentVideoId) return;

    appendMessage('You', question, 'user');
    chatHistory.push(`User: ${question}`);
    input.value = '';

    // Keep only last 10 messages for history (5 turns)
    if (chatHistory.length > 10) chatHistory = chatHistory.slice(-10);

    try {
        const response = await fetch('http://localhost:5000/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                video_id: currentVideoId,
                question: question,
                history: chatHistory.slice(0, -1) // Send history excluding the current question
            })
        });
        const data = await response.json();
        const answer = data.answer;
        appendMessage('AI', answer, 'ai');
        chatHistory.push(`AI: ${answer}`);

        // Final trim after AI response
        if (chatHistory.length > 10) chatHistory = chatHistory.slice(-10);
    } catch (err) {
        appendMessage('Error', 'Could not reach server.', 'ai');
    }
}

function formatMarkdown(text) {
    // Escape HTML to prevent XSS
    let html = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

    // Code blocks: ```code```
    html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>');

    // Inline code: `code`
    html = html.replace(/`([^`\n]+)`/g, '<code>$1</code>');

    // Bold: **text**
    html = html.replace(/\*\*([^\n]+?)\*\*/g, '<strong>$1</strong>');

    // Headings: # Header (support # to ###)
    html = html.replace(/^### (.*$)/gm, '<h3>$1</h3>');
    html = html.replace(/^## (.*$)/gm, '<h2>$1</h2>');
    html = html.replace(/^# (.*$)/gm, '<h1>$1</h1>');

    // Bullet points: * or -
    html = html.replace(/^\s*[-*]\s+(.*$)/gm, '<ul><li>$1</li></ul>');
    // Fix nested <ul> from the regex
    html = html.replace(/<\/ul>\n<ul>/g, '');

    // Paragraphs: double newlines
    html = html.replace(/\n\n/g, '<br><br>');
    // Single newlines:
    html = html.replace(/\n/g, '<br>');

    return html;
}

function appendMessage(sender, text, className) {
    const chatBox = document.getElementById('chatBox');
    const div = document.createElement('div');
    div.className = `msg ${className}`;

    // Format only if it's from AI
    const content = className === 'ai' ? formatMarkdown(text) : text;

    div.innerHTML = `<span>${sender}:</span> ${content}`;
    chatBox.appendChild(div);
    chatBox.scrollTop = chatBox.scrollHeight;
}
