# 🎮 TODO List

### 🐛 Bug Fixes
~~- [ ] **Button Click Issue**: Fix buttons becoming unresponsive after AI color theme changes~~
~~- [ ] **Score Display Bug**: Fix "Unknown" difficulty showing on scoreboard~~
~~- [ ] **Theme Persistence**: Ensure color changes persist across game sessions~~

### Feature: Manual Theme Editor (Non-AI Mode)
- [ ] **Color Picker UI**: Create manual color selection interface
- [ ] **Theme Presets**: Add predefined color schemes
  - Classic, Dark Mode, High Contrast, Colorblind-friendly
- [ ] **Theme Persistence**: Save custom themes to config

### Feature: Multi-Provider AI Model Switching
~~- [ ] **UI Enhancement**: Add provider selection dropdown (OpenAI/Anthropic) to Game Settings~~
~~- [ ] **Backend Integration**: Integrate LLM abstraction layer with config manager~~
~~- [ ] **Model Management**: Dynamic model list updates based on selected provider~~
~~- [ ] **Migration**: Update existing agents to use abstraction layer~~
~~- [ ] **Validation**: Add provider-specific API key validation~~
~~- [ ] **Error Handling**: Graceful fallback when switching providers fails~~

### Feature: Enhanced AI Query System
- [ ] **Historical Queries**: Enable AI to answer game history questions
  - "What was my best time?"
  - "How many games have I played today?"
  - "What's my average completion time?"
- [ ] **Tool Agent Integration**: Enable agent coordinator to transfer game score requests to tool agent
  - Route statistics queries to specialized score/stats agent
  - Seamless handoff from conversational agent to data retrieval agent
  - Unified response formatting back to user
- [ ] **Conversational Memory**: Improve context retention across sessions

### Feature: Advanced Role-Playing & Personality
~~- [ ] **Personality Depth**: Expand persona characteristics beyond basic traits~~
  ~~- Speaking patterns and vocabulary~~
  ~~- Emotional responses and reactions~~
  - Memory and consistency
- [ ] **Dynamic Prompts**: Context-aware prompt generation
  - Adapt to game progress and user mood
- [ ] **Persona Gallery**: Pre-built personality profiles with rich backstories
- [ ] **Custom Persona Builder**: Guided personality creation wizard

### Feature: Application Monitoring & Analytics
- [ ] **AI Token Usage Tracker**: Add menu item to display AI token consumption
  - Total tokens used (input/output)
  - Cost breakdown by provider
  - Usage trends and statistics
  - Session-based and historical data
- [ ] **Application Logs Viewer**: Add menu item to view application logs
  - Real-time log streaming
  - Log level filtering (Debug, Info, Warning, Error)
  - Search and export functionality
  - Clear logs option
- [ ] **Player Statistics Dashboard**: Add menu item to show comprehensive player stats
  - Total games played (wins/losses)
  - Total game time and average session length
  - Best completion times by difficulty
  - Win rate percentages
  - Achievement tracking and milestones
  - Historical performance trends