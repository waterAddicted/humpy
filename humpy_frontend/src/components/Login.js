import { useState } from "react";

export default function Login({
  setIsAuthenticated,
  setLoginImage,
  setBackgroundColor,
}) {
  const [login, setLogin] = useState(true);
  const [createAcc, setCreateAcc] = useState(false);
  const [isAuthenticatedLocal, setIsAuthenticatedLocal] = useState(false);

  const [emailLogin, setEmailLogin] = useState("");
  const [passwordLogin, setPasswordLogin] = useState("");

  const [emailRegister, setEmailRegister] = useState("");
  const [passwordRegister, setPasswordRegister] = useState("");
  const [ageRegister, setAgeRegister] = useState("");
  const [confirmPasswordRegister, setConfirmPasswordRegister] = useState("");

  const [error, setError] = useState("");

  const handleLoginClick = async () => {
    setError("");
    if (!emailLogin || !passwordLogin) {
      setError("Please fill in all fields.");
      return;
    }
    try {
      const response = await fetch("https://localhost:7043/api/customers");
      if (!response.ok) {
        setError("Failed to fetch users.");
        return;
      }
      const users = await response.json();
      const user = users.find((u) => u.user_email === emailLogin);
      if (!user) {
        setError("User not found.");
        return;
      }
      if (user.user_password !== passwordLogin) {
        setError("Incorrect password.");
        return;
      }
      localStorage.setItem("user_id", user.id_user);
      localStorage.setItem("user_level", user.user_level);
      setIsAuthenticated(true);
      setIsAuthenticatedLocal(true);
      setLoginImage("/humpy_visuals/wt1.jpg");
      setBackgroundColor("#587474");
      setTimeout(() => {
        setLoginImage("/humpy_visuals/logged.jpg");
        setBackgroundColor("#a8ece4");
      }, 4000);
    } catch (error) {
      setError("Something went wrong.");
    }
  };

  const handleCreateAccClick = async () => {
    if (
      !emailRegister ||
      !passwordRegister ||
      !ageRegister ||
      !confirmPasswordRegister
    ) {
      setError("Please fill in all fields.");
      return;
    }
    // age validation: non-negative integer and reasonable upper bound
    const ageInt = parseInt(String(ageRegister), 10);
    if (Number.isNaN(ageInt) || ageInt < 0 || ageInt > 120) {
      setError("Age must be between 0 and 120.");
      return;
    }
    if (passwordRegister !== confirmPasswordRegister) {
      setError("Passwords do not match.");
      return;
    }
    try {
      const response = await fetch("https://localhost:7043/api/customers", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          user_email: emailRegister,
          user_age: ageInt,
          user_password: passwordRegister,
          user_level: 0,
        }),
      });
      const data = await response.json();
      if (!response.ok) {
        setError(data || "Registration failed.");
        return;
      }
      alert("Account created successfully! You can now log in.");
      setLogin(true);
      setCreateAcc(false);
    } catch (error) {
      setError("Something went wrong.");
    }
  };

  if (isAuthenticatedLocal) {
    return null;
  }

  return (
    <div className="flex flex-col items-center gap-6 p-6 bg-gray-100 rounded-2xl shadow-lg w-80 transition-all duration-300 ease-in-out">
      {error && <div className="text-red-500 text-sm mb-4">{error}</div>}
      {login ? (
        <>
          <input
            type="text"
            placeholder="Email"
            value={emailLogin}
            onChange={(e) => setEmailLogin(e.target.value)}
            className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm mb-4"
          />
          <input
            type="password"
            placeholder="Password"
            value={passwordLogin}
            onChange={(e) => setPasswordLogin(e.target.value)}
            className="w-full p-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm mb-6"
          />
          <button
            onClick={handleLoginClick}
            className="w-full p-3 border rounded-lg bg-green-400 text-white hover:bg-green-700 transition duration-300"
          >
            Login
          </button>
          <button
            onClick={() => {
              setLogin(false);
              setCreateAcc(true);
            }}
            className="w-full p-3 border rounded-lg bg-blue-400 text-white hover:bg-blue-700 transition duration-300"
          >
            Register
          </button>
        </>
      ) : createAcc ? (
        <>
          <input
            type="text"
            placeholder="Email"
            value={emailRegister}
            onChange={(e) => setEmailRegister(e.target.value)}
            className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm mb-4"
          />
          <input
            type="number"
            placeholder="Age"
            value={ageRegister}
            min={0}
            step={1}
            onKeyDown={(e) => {
              if (e.key === '-' || e.key === '+' || e.key === 'e' || e.key === 'E') {
                e.preventDefault();
              }
            }}
            onChange={(e) => {
              const val = e.target.value;
              // keep only digits; clamp to 0..120
              const digits = val.replace(/[^0-9]/g, "");
              const num = digits === "" ? "" : String(Math.min(120, Math.max(0, parseInt(digits, 10))));
              setAgeRegister(num);
            }}
            className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm mb-4"
          />
          <input
            type="password"
            placeholder="Password"
            value={passwordRegister}
            onChange={(e) => setPasswordRegister(e.target.value)}
            className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm mb-4"
          />
          <input
            type="password"
            placeholder="Confirm Password"
            value={confirmPasswordRegister}
            onChange={(e) => setConfirmPasswordRegister(e.target.value)}
            className="w-full p-3 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm mb-6"
          />
          <button
            onClick={handleCreateAccClick}
            className="w-full p-3 border rounded-lg bg-green-700 text-white hover:bg-green-800 transition duration-300"
          >
            Register
          </button>
          <button
            onClick={() => {
              setLogin(true);
              setCreateAcc(false);
              setError("");
            }}
            className="w-full p-3 border rounded-lg bg-gray-300 text-gray-800 hover:bg-gray-400 transition duration-300 mt-2"
          >
            Back
          </button>
        </>
      ) : null}
    </div>
  );
}
