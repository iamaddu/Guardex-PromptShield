import { RouterProvider } from "react-router-dom";
import { router } from "@/app/routes";
import { ToastProvider } from "@/components/shared/toast/ToastProvider";
import { AuthProvider } from "@/features/auth/context/AuthContext";

function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </ToastProvider>
  );
}

export default App;