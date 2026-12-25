import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider, useAuth } from '../hooks/useAuth';
import { ThemeProvider } from '../hooks/useTheme';
import { AppLayout } from '../layouts/AppLayout';
import { Spinner } from '../components/ui';
import { LandingPage } from '../pages/LandingPage';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';
import { OnboardingPage } from '../pages/OnboardingPage';
import { DashboardPage } from '../pages/DashboardPage';
import { CoursesPage } from '../pages/CoursesPage';
import { CourseDetailPage } from '../pages/CourseDetailPage';
import { RoadmapPage } from '../pages/RoadmapPage';
import { TopicDetailPage } from '../pages/TopicDetailPage';
import { ResourcesPage } from '../pages/ResourcesPage';
import { VideoPlayerPage } from '../pages/VideoPlayerPage';
import { LectureProcessingPage } from '../pages/LectureProcessingPage';
import { NotesPage } from '../pages/NotesPage';
import { AssessmentsPage } from '../pages/AssessmentsPage';
import { AdaptiveInsightsPage } from '../pages/AdaptiveInsightsPage';
import { RagExamPrepPage } from '../pages/RagExamPrepPage';
import { CertificationsPage } from '../pages/CertificationsPage';
import { RevisionPage } from '../pages/RevisionPage';
import { AnalyticsPage } from '../pages/AnalyticsPage';
import { ProfileSettingsPage } from '../pages/ProfileSettingsPage';

const ProtectedRoute: React.FC<{ children: React.ReactElement }> = ({ children }) => {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="Restoring your session..." />;
  if (!user) return <Navigate to="/login" replace />;
  return children;
};

export const App: React.FC = () => (
  <ThemeProvider>
    <AuthProvider>
      <BrowserRouter future={{ v7_startTransition: true, v7_relativeSplatPath: true }}>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route
          path="/onboarding"
          element={
            <ProtectedRoute>
              <OnboardingPage />
            </ProtectedRoute>
          }
        />

        <Route
          element={
            <ProtectedRoute>
              <AppLayout />
            </ProtectedRoute>
          }
        >
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/courses" element={<CoursesPage />} />
          <Route path="/courses/:courseId" element={<CourseDetailPage />} />
          <Route path="/topics/:topicId" element={<TopicDetailPage />} />
          <Route path="/roadmap" element={<RoadmapPage />} />
          <Route path="/resources" element={<ResourcesPage />} />
          <Route path="/videos/:resourceId" element={<VideoPlayerPage />} />
          <Route path="/lectures/process" element={<LectureProcessingPage />} />
          <Route path="/notes" element={<NotesPage />} />
          <Route path="/assessments" element={<AssessmentsPage />} />
          <Route path="/adaptive" element={<AdaptiveInsightsPage />} />
          <Route path="/rag" element={<RagExamPrepPage />} />
          <Route path="/certifications" element={<CertificationsPage />} />
          <Route path="/revision" element={<RevisionPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/profile" element={<ProfileSettingsPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  </AuthProvider>
  </ThemeProvider>
);

export default App;
