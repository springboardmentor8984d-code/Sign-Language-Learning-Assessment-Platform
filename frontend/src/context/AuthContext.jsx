import { createContext, useContext, useState, useEffect, useCallback } from "react";

const AuthContext = createContext();

export function AuthProvider({ children }) {
    const [token, setToken] = useState(localStorage.getItem("token"));
    const [user, setUser] = useState(null);
    const [loadingUser, setLoadingUser] = useState(false);

    const fetchCurrentUser = useCallback(async (authToken) => {
        const jwt = authToken || token;
        if (!jwt) {
            setUser(null);
            return;
        }

        setLoadingUser(true);
        try {
            const response = await fetch("http://127.0.0.1:8000/users/me", {
                headers: {
                    "Authorization": `Bearer ${jwt}`
                }
            });
            if (response.ok) {
                const userData = await response.json();
                setUser(userData);
            } else {
                // Token invalid or expired
                setUser(null);
            }
        } catch (err) {
            console.warn("Could not fetch current user info:", err);
            setUser(null);
        } finally {
            setLoadingUser(false);
        }
    }, [token]);

    useEffect(() => {
        if (token) {
            fetchCurrentUser(token);
        } else {
            setUser(null);
        }
    }, [token, fetchCurrentUser]);

    const login = (jwt) => {
        localStorage.setItem("token", jwt);
        setToken(jwt);
        fetchCurrentUser(jwt);
    };

    const logout = () => {
        localStorage.removeItem("token");
        setToken(null);
        setUser(null);
    };

    return (
        <AuthContext.Provider
            value={{
                token,
                user,
                loadingUser,
                login,
                logout,
                refetchUser: fetchCurrentUser
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    return useContext(AuthContext);
}