import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import ProtectedRoute from './ProtectedRoute'
import AppShell from '../components/common/AppShell'
import LoginPage from '../pages/LoginPage'
import DashboardPage from '../pages/DashboardPage'
import AssociationPage from '../pages/AssociationPage'
import UsersPage from '../pages/UsersPage'
import LetterGeneratorPage from '../pages/LetterGeneratorPage'
import JobsPage from '../pages/JobsPage'
import TemplateManagerPage from '../pages/TemplateManagerPage'
import ExcelToolsPage from '../pages/ExcelToolsPage'
import FinancialChecksPage from '../pages/FinancialChecksPage'
import AccountingLayout from '../pages/accounting/AccountingLayout'
import AccountingOverview from '../pages/accounting/AccountingOverview'
import CdMaturityTool from '../pages/accounting/CdMaturityTool'
import NegativeBankTool from '../pages/accounting/NegativeBankTool'
import FdicTool from '../pages/accounting/FdicTool'
import ReceivablesTool from '../pages/accounting/ReceivablesTool'
import RevenueThresholdTool from '../pages/accounting/RevenueThresholdTool'
import BudgetGeneratorPage from '../pages/ai/BudgetGeneratorPage'
import NotFoundPage from '../pages/NotFoundPage'
import SettingsPage from '../pages/settings/SettingsPage'
import AuditPage from '../pages/AuditPage'
import RemindersPage from '../pages/RemindersPage'
import RequestsPage from '../pages/requests/RequestsPage'
import CouponOrderPage from '../pages/requests/CouponOrderPage'
import EmergencyCheckPage from '../pages/requests/EmergencyCheckPage'
import BankUpdatePage from '../pages/requests/BankUpdatePage'
import MailOutPage from '../pages/requests/MailOutPage'

const STAFF = ['manager', 'admin', 'super_admin'] as const

export default function AppRouter() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route
          path="/"
          element={
            <ProtectedRoute>
              <AppShell />
            </ProtectedRoute>
          }
        >
          <Route index element={<DashboardPage />} />
          <Route
            path="associations"
            element={
              <ProtectedRoute allowedRoles={['manager', 'admin', 'super_admin']}>
                <AssociationPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="users"
            element={
              <ProtectedRoute allowedRoles={['admin', 'super_admin']}>
                <UsersPage />
              </ProtectedRoute>
            }
          />
          <Route path="letters" element={<LetterGeneratorPage />} />
          <Route path="letters/generated" element={<Navigate to="/jobs" replace />} />
          <Route path="jobs" element={<JobsPage />} />
          <Route
            path="requests"
            element={
              <ProtectedRoute allowedRoles={[...STAFF]}>
                <RequestsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="requests/coupon-order"
            element={
              <ProtectedRoute allowedRoles={[...STAFF]}>
                <CouponOrderPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="requests/emergency-check"
            element={
              <ProtectedRoute allowedRoles={[...STAFF]}>
                <EmergencyCheckPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="requests/bank-update"
            element={
              <ProtectedRoute allowedRoles={[...STAFF]}>
                <BankUpdatePage />
              </ProtectedRoute>
            }
          />
          <Route
            path="requests/mail-out"
            element={
              <ProtectedRoute allowedRoles={[...STAFF]}>
                <MailOutPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="reminders"
            element={
              <ProtectedRoute allowedRoles={['admin', 'super_admin']}>
                <RemindersPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="templates"
            element={
              <ProtectedRoute allowedRoles={['admin', 'super_admin']}>
                <TemplateManagerPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="accounting"
            element={
              <ProtectedRoute allowedRoles={['admin', 'super_admin']}>
                <AccountingLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AccountingOverview />} />
            <Route path="review" element={<FinancialChecksPage />} />
            <Route path="audit-threshold" element={<RevenueThresholdTool />} />
            <Route path="fdic" element={<FdicTool />} />
            <Route path="cd-maturity" element={<CdMaturityTool />} />
            <Route path="negative-bank" element={<NegativeBankTool />} />
            <Route path="ar-prepaid" element={<ReceivablesTool />} />
            <Route path="reserve-schedule" element={<ExcelToolsPage />} />
          </Route>
          {/* Old locations, kept so bookmarks still work. */}
          <Route path="financials" element={<Navigate to="/accounting/review" replace />} />
          <Route path="excel" element={<Navigate to="/accounting/reserve-schedule" replace />} />
          <Route path="ai" element={<Navigate to="/ai/budget" replace />} />
          <Route
            path="ai/budget"
            element={
              <ProtectedRoute allowedRoles={['admin', 'super_admin']}>
                <BudgetGeneratorPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="audit"
            element={
              <ProtectedRoute allowedRoles={['super_admin']}>
                <AuditPage />
              </ProtectedRoute>
            }
          />
          <Route path="settings" element={<SettingsPage />} />
        </Route>
        <Route path="/404" element={<NotFoundPage />} />
        <Route path="*" element={<Navigate to="/404" replace />} />
      </Routes>
    </BrowserRouter>
  )
}
