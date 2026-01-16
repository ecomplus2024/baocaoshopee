import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { Welcome } from './pages/Welcome';
import { ImportStep } from './pages/ImportStep';
import { ReportStep } from './pages/ReportStep';

import { FeedbackButton } from './components/FeedbackButton';

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Welcome />} />
        <Route path="/import" element={<ImportStep />} />
        <Route path="/report/transient" element={<ReportStep />} />
        <Route path="*" element={<Navigate to="/" />} />
      </Routes>
      <FeedbackButton />
    </BrowserRouter>
  );
}

export default App;
