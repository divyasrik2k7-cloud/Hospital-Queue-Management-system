#include "pch.h"
#include <string>
#include <unordered_map>
#include <queue>
#include <sstream>
#include <algorithm>
#include <mutex>
#include <fstream>
#include <cctype>

using namespace std;

unordered_map<string, pair<string, int>> symptomToDepartment;

struct Patient {
    string name;
    int age;
    string symptoms;
    int priority;

    Patient(string n, int a, string s, int p)
        : name(n), age(a), symptoms(s), priority(p) {}

    bool operator<(const Patient& other) const {
        return priority > other.priority;     }
};

unordered_map<string, priority_queue<Patient>> departmentQueues;
mutex queueMutex;
void loadSymptomsFromFile(const string& filename) {
    ifstream file(filename);
    string line;
    while (getline(file, line)) {
        istringstream iss(line);
        string symptom, department, severityStr;
        if (getline(iss, symptom, ',') && getline(iss, department, ',') && getline(iss, severityStr)) {
            transform(symptom.begin(), symptom.end(), symptom.begin(), ::tolower);
            int severity = stoi(severityStr);
            symptomToDepartment[symptom] = { department, severity };
        }
    }
}

string assignDepartment(const string& symptoms, int age) {
    string s = symptoms;
    transform(s.begin(), s.end(), s.begin(), ::tolower);

    for (const auto& pair : symptomToDepartment) {
        const string& keyword = pair.first;
        const string& department = pair.second.first;
        if (s.find(keyword) != string::npos) {
            // Age-based override
            if (department == "Pediatrics" && age > 18) return "General Medicine";
            if (department == "Geriatrics" && age < 60) return "General Medicine";
            return department;
        }
    }

    return "General Medicine"; 
}

// Calculate priority score based on age and symptom severity
int calculatePriority(int age, const string& symptoms) {
    int score = 0;
    if (age < 5 || age > 75) score += 2;

    string s = symptoms;
    transform(s.begin(), s.end(), s.begin(), ::tolower);

    for (const auto& pair : symptomToDepartment) {
        const string& keyword = pair.first;
        int severity = pair.second.second;
        if (s.find(keyword) != string::npos) {
            score += severity;
        }
    }

    int priority = 5 - score;
    return max(priority, 1);
}

// DLL-exposed: Register a new patient
extern "C" __declspec(dllexport)
void registerPatient(const char* name, int age, const char* symptoms) {
    static bool initialized = false;
    if (!initialized) {
        loadSymptomsFromFile("symptoms.txt");
        initialized = true;

        // Initialize all departments with empty queues
        for (const auto& pair : symptomToDepartment) {
            const string& dept = pair.second.first;
            departmentQueues[dept];  // Ensure department exists
        }
        departmentQueues["General Medicine"];  // Ensure fallback exists
    }

    string nameStr(name ? name : "");
    string symptomsStr(symptoms ? symptoms : "");
    string dept = assignDepartment(symptomsStr, age);
    int priority = calculatePriority(age, symptomsStr);
    Patient p(nameStr, age, symptomsStr, priority);

    lock_guard<mutex> lock(queueMutex);
    departmentQueues[dept].push(p);
}

// DLL-exposed: Get queue for a department
extern "C" __declspec(dllexport)
const char* getQueue(const char* department) {
    static string result;
    ostringstream out;
    string dept(department ? department : "");

    lock_guard<mutex> lock(queueMutex);
    auto it = departmentQueues.find(dept);
    if (it == departmentQueues.end()) {
        result = "";
        return result.c_str();
    }

    priority_queue<Patient> temp = it->second;
    while (!temp.empty()) {
        Patient p = temp.top(); temp.pop();
        out << p.name << "," << p.age << "," << p.symptoms << "," << p.priority << "\n";
    }

    result = out.str();
    return result.c_str();
}

// DLL-exposed: Process next patient in a department
extern "C" __declspec(dllexport)
const char* processNextPatient(const char* department) {
    static string result;
    string dept(department ? department : "");

    lock_guard<mutex> lock(queueMutex);
    auto it = departmentQueues.find(dept);
    if (it == departmentQueues.end() || it->second.empty()) {
        result = "No patients in " + dept + " queue.";
        return result.c_str();
    }

    Patient p = it->second.top(); it->second.pop();
    ostringstream out;
    out << "Processing " << p.name << " from " << dept << ":\n";
    out << "Age: " << p.age << "\nSymptoms: " << p.symptoms << "\nPriority: " << p.priority;

    result = out.str();
    return result.c_str();
}