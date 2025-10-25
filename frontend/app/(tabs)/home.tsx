import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  StyleSheet,
  SafeAreaView,
  ScrollView,
  TouchableOpacity,
  ActivityIndicator,
  RefreshControl,
} from "react-native";
import { useAuth } from "../../contexts/AuthContext";
import { Ionicons } from "@expo/vector-icons";
import axios from "axios";
import Constants from "expo-constants";
import { format } from "date-fns";

const BACKEND_URL = Constants.expoConfig?.extra?.EXPO_PUBLIC_BACKEND_URL || process.env.EXPO_PUBLIC_BACKEND_URL;

interface Medication {
  id: string;
  name: string;
  dosage: string;
  times: string[];
}

interface Intake {
  id: string;
  medication_name: string;
  scheduled_time: string;
  status: string;
}

export default function Home() {
  const { user, token } = useAuth();
  const [todayIntakes, setTodayIntakes] = useState<Intake[]>([]);
  const [medications, setMedications] = useState<Medication[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [stats, setStats] = useState({ taken: 0, pending: 0, skipped: 0 });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    try {
      const [intakesRes, medsRes] = await Promise.all([
        axios.get(`${BACKEND_URL}/api/intakes/today`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
        axios.get(`${BACKEND_URL}/api/medications`, {
          headers: { Authorization: `Bearer ${token}` },
        }),
      ]);

      setTodayIntakes(intakesRes.data);
      setMedications(medsRes.data);

      // Calculate stats
      const taken = intakesRes.data.filter((i: Intake) => i.status === "taken").length;
      const pending = intakesRes.data.filter((i: Intake) => i.status === "pending").length;
      const skipped = intakesRes.data.filter((i: Intake) => i.status === "skipped").length;
      setStats({ taken, pending, skipped });
    } catch (error) {
      console.error("Error loading data:", error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadData();
  };

  const markAsTaken = async (intakeId: string, medicationId: string) => {
    try {
      await axios.put(
        `${BACKEND_URL}/api/intakes/${intakeId}`,
        {
          medication_id: medicationId,
          scheduled_time: new Date().toISOString(),
          status: "taken",
          taken_time: new Date().toISOString(),
        },
        {
          headers: { Authorization: `Bearer ${token}` },
        }
      );
      loadData();
    } catch (error) {
      console.error("Error marking as taken:", error);
    }
  };

  if (loading) {
    return (
      <View style={styles.centered}>
        <ActivityIndicator size="large" color="#007AFF" />
      </View>
    );
  }

  return (
    <SafeAreaView style={styles.container}>
      <ScrollView
        style={styles.scrollView}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
      >
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Hello, {user?.name}!</Text>
            <Text style={styles.date}>{format(new Date(), "EEEE, MMMM d")}</Text>
          </View>
          <View style={styles.iconCircle}>
            <Ionicons name="medical" size={32} color="#007AFF" />
          </View>
        </View>

        {/* Stats Cards */}
        <View style={styles.statsContainer}>
          <View style={[styles.statCard, { backgroundColor: "#E8F5E9" }]}>
            <Ionicons name="checkmark-circle" size={24} color="#4CAF50" />
            <Text style={styles.statNumber}>{stats.taken}</Text>
            <Text style={styles.statLabel}>Taken</Text>
          </View>
          <View style={[styles.statCard, { backgroundColor: "#FFF3E0" }]}>
            <Ionicons name="time" size={24} color="#FF9800" />
            <Text style={styles.statNumber}>{stats.pending}</Text>
            <Text style={styles.statLabel}>Pending</Text>
          </View>
          <View style={[styles.statCard, { backgroundColor: "#FFEBEE" }]}>
            <Ionicons name="close-circle" size={24} color="#F44336" />
            <Text style={styles.statNumber}>{stats.skipped}</Text>
            <Text style={styles.statLabel}>Skipped</Text>
          </View>
        </View>

        {/* Today's Medications */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Today's Schedule</Text>
          {todayIntakes.length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons name="calendar-outline" size={48} color="#ccc" />
              <Text style={styles.emptyText}>No medications scheduled for today</Text>
            </View>
          ) : (
            todayIntakes.map((intake) => (
              <View key={intake.id} style={styles.medicationCard}>
                <View style={styles.medicationInfo}>
                  <Text style={styles.medicationName}>{intake.medication_name}</Text>
                  <Text style={styles.medicationTime}>
                    {format(new Date(intake.scheduled_time), "h:mm a")}
                  </Text>
                </View>
                <TouchableOpacity
                  style={[
                    styles.statusButton,
                    intake.status === "taken" && styles.takenButton,
                  ]}
                  onPress={() => markAsTaken(intake.id, intake.medication_name)}
                  disabled={intake.status === "taken"}
                >
                  <Ionicons
                    name={
                      intake.status === "taken"
                        ? "checkmark-circle"
                        : "ellipse-outline"
                    }
                    size={24}
                    color={intake.status === "taken" ? "#4CAF50" : "#007AFF"}
                  />
                </TouchableOpacity>
              </View>
            ))
          )}
        </View>

        {/* My Medications */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>My Medications</Text>
          {medications.length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons name="medical-outline" size={48} color="#ccc" />
              <Text style={styles.emptyText}>No medications added yet</Text>
              <Text style={styles.emptySubtext}>Tap the + tab to add your first medication</Text>
            </View>
          ) : (
            medications.map((med) => (
              <View key={med.id} style={styles.medCard}>
                <View style={styles.medIconContainer}>
                  <Ionicons name="medical" size={24} color="#007AFF" />
                </View>
                <View style={styles.medInfo}>
                  <Text style={styles.medName}>{med.name}</Text>
                  <Text style={styles.medDosage}>{med.dosage}</Text>
                  <Text style={styles.medTimes}>
                    {med.times?.join(", ") || "No times set"}
                  </Text>
                </View>
              </View>
            ))
          )}
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: "#f5f5f5",
  },
  centered: {
    flex: 1,
    justifyContent: "center",
    alignItems: "center",
  },
  scrollView: {
    flex: 1,
  },
  header: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    padding: 24,
    backgroundColor: "#fff",
  },
  greeting: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#000",
  },
  date: {
    fontSize: 14,
    color: "#666",
    marginTop: 4,
  },
  iconCircle: {
    width: 56,
    height: 56,
    borderRadius: 28,
    backgroundColor: "#E3F2FD",
    justifyContent: "center",
    alignItems: "center",
  },
  statsContainer: {
    flexDirection: "row",
    padding: 24,
    gap: 12,
  },
  statCard: {
    flex: 1,
    padding: 16,
    borderRadius: 12,
    alignItems: "center",
  },
  statNumber: {
    fontSize: 24,
    fontWeight: "bold",
    marginTop: 8,
    color: "#000",
  },
  statLabel: {
    fontSize: 12,
    color: "#666",
    marginTop: 4,
  },
  section: {
    padding: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "bold",
    marginBottom: 16,
    color: "#000",
  },
  medicationCard: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    backgroundColor: "#fff",
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  medicationInfo: {
    flex: 1,
  },
  medicationName: {
    fontSize: 16,
    fontWeight: "600",
    color: "#000",
  },
  medicationTime: {
    fontSize: 14,
    color: "#666",
    marginTop: 4,
  },
  statusButton: {
    padding: 8,
  },
  takenButton: {
    opacity: 0.5,
  },
  emptyState: {
    alignItems: "center",
    padding: 32,
    backgroundColor: "#fff",
    borderRadius: 12,
  },
  emptyText: {
    fontSize: 16,
    color: "#666",
    marginTop: 16,
    textAlign: "center",
  },
  emptySubtext: {
    fontSize: 14,
    color: "#999",
    marginTop: 8,
    textAlign: "center",
  },
  medCard: {
    flexDirection: "row",
    backgroundColor: "#fff",
    padding: 16,
    borderRadius: 12,
    marginBottom: 12,
  },
  medIconContainer: {
    width: 48,
    height: 48,
    borderRadius: 24,
    backgroundColor: "#E3F2FD",
    justifyContent: "center",
    alignItems: "center",
    marginRight: 16,
  },
  medInfo: {
    flex: 1,
  },
  medName: {
    fontSize: 16,
    fontWeight: "600",
    color: "#000",
  },
  medDosage: {
    fontSize: 14,
    color: "#666",
    marginTop: 4,
  },
  medTimes: {
    fontSize: 12,
    color: "#999",
    marginTop: 4,
  },
});
