import Sidebar from "../components/Sidebar";
import Navbar from "../components/Navbar";

function MainLayout({ children }) {
    return (
        <div className="flex min-h-screen bg-slate-100 dark:bg-slate-950 text-slate-900 dark:text-slate-100 transition-colors">

            <Sidebar />

            <div className="flex-1 flex flex-col min-w-0">

                <Navbar />

                <main className="flex-1 p-6 md:p-8 overflow-y-auto">
                    {children}
                </main>

            </div>

        </div>
    );
}


export default MainLayout;