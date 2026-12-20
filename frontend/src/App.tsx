import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { Layout } from './components/Layout';
import { Loader } from './components/ui';
import { Landing } from './pages/Landing';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { Onboarding } from './pages/Onboarding';
import { Dashboard } from './pages/Dashboard';
import { Resume } from './pages/Resume';
import { Jobs } from './pages/Jobs';
import { GapAnalysis } from './pages/GapAnalysis';
import { SkillGraphPage } from './pages/SkillGraphPage';
import { Roadmap } from './pages/Roadmap';
import { Projects } from './pages/Projects';
import { GitHubEvidence } from './pages/GitHubEvidence';
import { Assessments } from './pages/Assessments';
import { AWSActivity } from './pages/AWSActivity';
import { Settings } from './pages/Settings';
import { RoleMatcher } from './pages/RoleMatcher';
import { CredentialPage } from './pages/CredentialPage';

const Protected: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { loading } = useAuth();
  if (loading) return <Loader label="Loading SkillGraph..." />;
  return <Layout>{children}</Layout>;
};

export const App: React.FC = () => (
  <AuthProvider>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Protected><Dashboard /></Protected>} />
        <Route path="/landing" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/c/:id" element={<CredentialPage />} />
        <Route path="/onboarding" element={<Protected><Onboarding /></Protected>} />
        <Route path="/dashboard" element={<Protected><Dashboard /></Protected>} />
        <Route path="/resume" element={<Protected><Resume /></Protected>} />
        <Route path="/jobs" element={<Protected><Jobs /></Protected>} />
        <Route path="/matcher" element={<Protected><RoleMatcher /></Protected>} />
        <Route path="/gap-analysis" element={<Protected><GapAnalysis /></Protected>} />
        <Route path="/skillgraph" element={<Protected><SkillGraphPage /></Protected>} />
        <Route path="/roadmap" element={<Protected><Roadmap /></Protected>} />
        <Route path="/projects" element={<Protected><Projects /></Protected>} />
        <Route path="/github" element={<Protected><GitHubEvidence /></Protected>} />
        <Route path="/assessments" element={<Protected><Assessments /></Protected>} />
        <Route path="/aws-activity" element={<Protected><AWSActivity /></Protected>} />
        <Route path="/settings" element={<Protected><Settings /></Protected>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
);

export default App;
