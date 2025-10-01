import React, { useState, useEffect, useRef } from 'react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || '';

function App() {
  const [text, setText] = useState('');
  const [mode, setMode] = useState('honest');
  const [includeSuggestions, setIncludeSuggestions] = useState(false);
  const [loading, setLoading] = useState(false);
  const [feedback, setFeedback] = useState(null);
  const [history, setHistory] = useState([]);
  const [showHistory, setShowHistory] = useState(false);
  const [typingText, setTypingText] = useState({ critique: '', counterpoints: '', suggestions: '' });
  const [isTyping, setIsTyping] = useState(false);
  
  const feedbackRef = useRef(null);

  // Load history from localStorage on mount
  useEffect(() => {
    const savedHistory = localStorage.getItem('savvyHistory');
    if (savedHistory) {
      try {
        setHistory(JSON.parse(savedHistory));
      } catch (e) {
        console.error('Failed to load history:', e);
      }
    }
  }, []);

  // Save history to localStorage whenever it changes
  useEffect(() => {
    if (history.length > 0) {
      localStorage.setItem('savvyHistory', JSON.stringify(history));
    }
  }, [history]);

  // Typing animation effect
  useEffect(() => {
    if (!feedback || !isTyping) return;

    let critiqueIndex = 0;
    let counterpointsIndex = 0;
    let suggestionsIndex = 0;
    let currentSection = 'critique';

    const typeSpeed = 5; // milliseconds per character

    const typeWriter = setInterval(() => {
      if (currentSection === 'critique' && critiqueIndex < feedback.critique.length) {
        setTypingText(prev => ({
          ...prev,
          critique: feedback.critique.substring(0, critiqueIndex + 1)
        }));
        critiqueIndex++;
      } else if (currentSection === 'critique') {
        currentSection = 'counterpoints';
      } else if (currentSection === 'counterpoints' && counterpointsIndex < feedback.counterpoints.length) {
        setTypingText(prev => ({
          ...prev,
          counterpoints: feedback.counterpoints.substring(0, counterpointsIndex + 1)
        }));
        counterpointsIndex++;
      } else if (currentSection === 'counterpoints') {
        currentSection = 'suggestions';
      } else if (currentSection === 'suggestions' && feedback.suggestions && suggestionsIndex < feedback.suggestions.length) {
        setTypingText(prev => ({
          ...prev,
          suggestions: feedback.suggestions.substring(0, suggestionsIndex + 1)
        }));
        suggestionsIndex++;
      } else {
        setIsTyping(false);
        clearInterval(typeWriter);
      }
    }, typeSpeed);

    return () => clearInterval(typeWriter);
  }, [feedback, isTyping]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    
    if (!text.trim() || text.length < 10) {
      alert('Please enter at least 10 characters for meaningful feedback.');
      return;
    }

    setLoading(true);
    setFeedback(null);
    setTypingText({ critique: '', counterpoints: '', suggestions: '' });

    try {
      const response = await fetch(`${BACKEND_URL}/api/feedback`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          text,
          mode,
          include_suggestions: includeSuggestions,
        }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Failed to get feedback');
      }

      const data = await response.json();
      setFeedback(data);
      setIsTyping(true);

      // Add to history (keep last 5)
      const newHistoryItem = {
        id: data.session_id,
        text: text.substring(0, 100) + (text.length > 100 ? '...' : ''),
        mode,
        timestamp: new Date().toISOString(),
        feedback: data,
      };
      
      setHistory(prev => {
        const updated = [newHistoryItem, ...prev];
        return updated.slice(0, 5); // Keep only last 5
      });

      // Scroll to feedback
      setTimeout(() => {
        feedbackRef.current?.scrollIntoView({ behavior: 'smooth' });
      }, 100);

    } catch (error) {
      alert(`Error: ${error.message}`);
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = (section) => {
    const textToCopy = section === 'all' 
      ? `CRITIQUE:\n${feedback.critique}\n\nCOUNTERPOINTS:\n${feedback.counterpoints}${feedback.suggestions ? `\n\nSUGGESTIONS:\n${feedback.suggestions}` : ''}`
      : feedback[section];
    
    navigator.clipboard.writeText(textToCopy);
    alert('Copied to clipboard!');
  };

  const handleExportPDF = () => {
    // Simple PDF export using print
    const printWindow = window.open('', '_blank');
    printWindow.document.write(`
      <html>
        <head>
          <title>Savvy AI Feedback</title>
          <style>
            body { font-family: Arial, sans-serif; padding: 40px; line-height: 1.6; }
            h1 { color: #E63946; }
            h2 { color: #333; margin-top: 30px; }
            .section { margin-bottom: 20px; }
            .footer { margin-top: 40px; color: #666; font-size: 12px; }
          </style>
        </head>
        <body>
          <h1>Savvy AI - Brutal Feedback Report</h1>
          <p><strong>Mode:</strong> ${mode.toUpperCase()}</p>
          <p><strong>Date:</strong> ${new Date().toLocaleDateString()}</p>
          
          <div class="section">
            <h2>Your Input:</h2>
            <p>${text}</p>
          </div>
          
          <div class="section">
            <h2>Critique:</h2>
            <p>${feedback.critique}</p>
          </div>
          
          <div class="section">
            <h2>Counterpoints:</h2>
            <p>${feedback.counterpoints}</p>
          </div>
          
          ${feedback.suggestions ? `
          <div class="section">
            <h2>Suggestions:</h2>
            <p>${feedback.suggestions}</p>
          </div>
          ` : ''}
          
          <div class="footer">
            <p>Generated by Savvy AI - Brutal Honesty. Smart Feedback.</p>
            <p>Warning: Feelings may be hurt. Growth guaranteed.</p>
          </div>
        </body>
      </html>
    `);
    printWindow.document.close();
    printWindow.print();
  };

  const loadHistoryItem = (item) => {
    setFeedback(item.feedback);
    setTypingText({
      critique: item.feedback.critique,
      counterpoints: item.feedback.counterpoints,
      suggestions: item.feedback.suggestions || ''
    });
    setIsTyping(false);
    setShowHistory(false);
    setTimeout(() => {
      feedbackRef.current?.scrollIntoView({ behavior: 'smooth' });
    }, 100);
  };

  const clearHistory = () => {
    if (window.confirm('Are you sure you want to clear all history?')) {
      setHistory([]);
      localStorage.removeItem('savvyHistory');
    }
  };

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <h1 className="title">Savvy AI</h1>
          <p className="subtitle">Brutal Honesty. Smart Feedback.</p>
          <p className="tagline">Finally, feedback that doesn't sugarcoat.</p>
        </div>
      </header>

      <div className="container">
        {/* History Sidebar */}
        <div className={`history-sidebar ${showHistory ? 'open' : ''}`}>
          <div className="history-header">
            <h3>History</h3>
            <button className="close-btn" onClick={() => setShowHistory(false)}>×</button>
          </div>
          
          {history.length === 0 ? (
            <p className="no-history">No history yet. Get some brutal feedback first!</p>
          ) : (
            <>
              <div className="history-list">
                {history.map(item => (
                  <div 
                    key={item.id} 
                    className="history-item"
                    onClick={() => loadHistoryItem(item)}
                  >
                    <div className="history-mode">{item.mode.toUpperCase()}</div>
                    <div className="history-text">{item.text}</div>
                    <div className="history-date">
                      {new Date(item.timestamp).toLocaleDateString()}
                    </div>
                  </div>
                ))}
              </div>
              <button className="clear-history-btn" onClick={clearHistory}>
                Clear All History
              </button>
            </>
          )}
        </div>

        {/* Main Content */}
        <div className="main-content">
          {/* Input Form */}
          <form onSubmit={handleSubmit} className="input-form">
            <textarea
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Paste your text, writing, or idea here... (up to 5000 characters)

Try typing 'be nice' if you're feeling brave..."
              maxLength={5000}
              className="text-input"
              rows={8}
            />
            
            <div className="char-count">
              {text.length} / 5000 characters
            </div>

            <div className="controls">
              <div className="control-group">
                <label htmlFor="mode">Feedback Mode:</label>
                <select
                  id="mode"
                  value={mode}
                  onChange={(e) => setMode(e.target.value)}
                  className="mode-select"
                >
                  <option value="mild">Mild (Direct but Measured)</option>
                  <option value="honest">Honest (Completely Direct)</option>
                  <option value="brutal">Brutal (Savage & Merciless)</option>
                </select>
              </div>

              <div className="control-group toggle-group">
                <label className="toggle-label">
                  <input
                    type="checkbox"
                    checked={includeSuggestions}
                    onChange={(e) => setIncludeSuggestions(e.target.checked)}
                    className="toggle-input"
                  />
                  <span className="toggle-text">Include Suggestions</span>
                </label>
              </div>
            </div>

            <div className="button-group">
              <button
                type="submit"
                disabled={loading || text.length < 10}
                className="submit-btn"
              >
                {loading ? 'Sharpening knives... preparing brutal honesty...' : 'Get Brutal Feedback'}
              </button>
              
              {history.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowHistory(!showHistory)}
                  className="history-btn"
                >
                  {showHistory ? 'Hide History' : 'Show History'}
                </button>
              )}
            </div>
          </form>

          {/* Feedback Output */}
          {feedback && (
            <div ref={feedbackRef} className="feedback-output">
              <div className="feedback-header">
                <h2>Your Feedback</h2>
                <div className="feedback-actions">
                  <button onClick={() => handleCopy('all')} className="action-btn">
                    📋 Copy All
                  </button>
                  <button onClick={handleExportPDF} className="action-btn">
                    📄 Export PDF
                  </button>
                </div>
              </div>

              {/* Critique Section */}
              <div className="feedback-section">
                <div className="section-header">
                  <h3>💥 Critique</h3>
                  <button onClick={() => handleCopy('critique')} className="copy-section-btn">
                    Copy
                  </button>
                </div>
                <div className="section-content">
                  {typingText.critique || feedback.critique}
                  {isTyping && typingText.critique.length < feedback.critique.length && (
                    <span className="cursor">|</span>
                  )}
                </div>
              </div>

              {/* Counterpoints Section */}
              <div className="feedback-section">
                <div className="section-header">
                  <h3>⚡ Counterpoints</h3>
                  <button onClick={() => handleCopy('counterpoints')} className="copy-section-btn">
                    Copy
                  </button>
                </div>
                <div className="section-content">
                  {typingText.counterpoints || feedback.counterpoints}
                  {isTyping && typingText.critique.length >= feedback.critique.length && 
                   typingText.counterpoints.length < feedback.counterpoints.length && (
                    <span className="cursor">|</span>
                  )}
                </div>
              </div>

              {/* Suggestions Section (if enabled) */}
              {feedback.suggestions && (
                <div className="feedback-section suggestions">
                  <div className="section-header">
                    <h3>💡 Suggestions</h3>
                    <button onClick={() => handleCopy('suggestions')} className="copy-section-btn">
                      Copy
                    </button>
                  </div>
                  <div className="section-content">
                    {typingText.suggestions || feedback.suggestions}
                    {isTyping && 
                     typingText.critique.length >= feedback.critique.length &&
                     typingText.counterpoints.length >= feedback.counterpoints.length &&
                     typingText.suggestions.length < feedback.suggestions.length && (
                      <span className="cursor">|</span>
                    )}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Footer */}
      <footer className="footer">
        <p className="warning">⚠️ Warning: Feelings may be hurt. Growth guaranteed.</p>
        <p className="credit">Powered by Savvy AI • Built for truth-seekers</p>
      </footer>
    </div>
  );
}

export default App;