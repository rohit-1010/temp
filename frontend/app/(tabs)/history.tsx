import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  StyleSheet,
  SafeAreaView,
  ScrollView,
  ActivityIndicator,
  RefreshControl,
} from "react-native";
import { useAuth } from "../../contexts/AuthContext";
import { Ionicons } from "@expo/vector-icons";
import axios from "axios";
import Constants from "expo-constants";
import { format, startOfWeek, subDays } from "date-fns";

const BACKEND_URL = process.env.EXPO_PUBLIC_BACKEND_URL;

interface Intake {
  id: string;
  medication_name: string;
  scheduled_time: string;
  taken_time?: string;
  status: string;
  notes?: string;
}

interface Stats {
  total: number;
  taken: number;
  skipped: number;
  pending: number;
  adherence_rate: number;
}

export default function History() {
  const { token } = useAuth();
  const [intakes, setIntakes] = useState<Intake[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    loadHistory();
  }, []);

  const loadHistory = async () => {
    try {
      const weekAgo = subDays(new Date(), 7).toISOString();
      const now = new Date().toISOString();

      const [intakesRes, statsRes] = await Promise.all([
        axios.get(
          `${BACKEND_URL}/api/intakes?start_date=${weekAgo}&end_date=${now}`,
          { headers: { Authorization: `Bearer ${token}` } }
        ),
        axios.get(
          `${BACKEND_URL}/api/stats/adherence?start_date=${weekAgo}&end_date=${now}`,
          { headers: { Authorization: `Bearer ${token}` } }
        ),
      ]);

      setIntakes(intakesRes.data);
      setStats(statsRes.data);
    } catch (error) {
      console.error("Error loading history:", error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const onRefresh = () => {
    setRefreshing(true);
    loadHistory();
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case "taken":
        return <Ionicons name="checkmark-circle" size={20} color="#4CAF50" />;
      case "skipped":
        return <Ionicons name="close-circle" size={20} color="#F44336" />;
      default:
        return <Ionicons name="time" size={20} color="#FF9800" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case "taken":
        return "#E8F5E9";
      case "skipped":
        return "#FFEBEE";
      default:
        return "#FFF3E0";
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
      <View style={styles.header}>
        <Text style={styles.headerTitle}>Medication History</Text>
        <Text style={styles.headerSubtitle}>Last 7 days</Text>
      </View>

      <ScrollView
        style={styles.scrollView}
        contentContainerStyle={styles.scrollContent}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
      >
        {/* Adherence Stats */}
        {stats && (
          <View style={styles.statsCard}>
            <View style={styles.statRow}>
              <Text style={styles.statLabel}>Adherence Rate</Text>
              <Text style={styles.statValue}>{stats.adherence_rate}%</Text>
            </View>
            <View style={styles.progressBar}>
              <View
                style={[
                  styles.progressFill,
                  { width: `${stats.adherence_rate}%` },
                ]}
              />
            </View>
            <View style={styles.statsGrid}>
              <View style={styles.miniStat}>
                <Ionicons name="checkmark-circle" size={24} color="#4CAF50" />
                <Text style={styles.miniStatValue}>{stats.taken}</Text>
                <Text style={styles.miniStatLabel}>Taken</Text>
              </View>
              <View style={styles.miniStat}>
                <Ionicons name="time" size={24} color="#FF9800" />
                <Text style={styles.miniStatValue}>{stats.pending}</Text>
                <Text style={styles.miniStatLabel}>Pending</Text>
              </View>
              <View style={styles.miniStat}>
                <Ionicons name="close-circle" size={24} color="#F44336" />
                <Text style={styles.miniStatValue}>{stats.skipped}</Text>
                <Text style={styles.miniStatLabel}>Skipped</Text>
              </View>
            </View>
          </View>
        )}

        {/* History List */}
        <View style={styles.section}>
          <Text style={styles.sectionTitle}>Recent Activity</Text>
          {intakes.length === 0 ? (
            <View style={styles.emptyState}>
              <Ionicons name="time-outline" size={48} color="#ccc" />
              <Text style={styles.emptyText}>No history yet</Text>
              <Text style={styles.emptySubtext}>
                Your medication intake history will appear here
              </Text>
            </View>
          ) : (
            intakes.map((intake) => (
              <View
                key={intake.id}
                style={[
                  styles.historyCard,
                  { backgroundColor: getStatusColor(intake.status) },
                ]}
              >
                <View style={styles.historyHeader}>
                  <View style={styles.historyInfo}>
                    <Text style={styles.historyMedName}>
                      {intake.medication_name}
                    </Text>
                    <Text style={styles.historyDate}>
                      {format(new Date(intake.scheduled_time), "MMM d, h:mm a")}
                    </Text>
                  </View>
                  {getStatusIcon(intake.status)}
                </View>
                {intake.taken_time && (
                  <Text style={styles.historyTakenTime}>
                    Taken at {format(new Date(intake.taken_time), "h:mm a")}
                  </Text>
                )}
                {intake.notes && (
                  <Text style={styles.historyNotes}>{intake.notes}</Text>
                )}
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
  header: {
    backgroundColor: "#fff",
    padding: 24,
    paddingTop: 16,
    borderBottomWidth: 1,
    borderBottomColor: "#eee",
  },
  headerTitle: {
    fontSize: 28,
    fontWeight: "bold",
    color: "#000",
  },
  headerSubtitle: {
    fontSize: 14,
    color: "#666",
    marginTop: 4,
  },
  scrollView: {
    flex: 1,
  },
  scrollContent: {
    padding: 16,
  },
  statsCard: {
    backgroundColor: "#fff",
    borderRadius: 12,
    padding: 20,
    marginBottom: 16,
  },
  statRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 12,
  },
  statLabel: {
    fontSize: 16,
    fontWeight: "600",
    color: "#333",
  },
  statValue: {
    fontSize: 24,
    fontWeight: "bold",
    color: "#007AFF",
  },
  progressBar: {
    height: 8,
    backgroundColor: "#f0f0f0",
    borderRadius: 4,
    overflow: "hidden",
    marginBottom: 20,
  },
  progressFill: {
    height: "100%",
    backgroundColor: "#4CAF50",
  },
  statsGrid: {
    flexDirection: "row",
    justifyContent: "space-around",
  },
  miniStat: {
    alignItems: "center",
  },
  miniStatValue: {
    fontSize: 18,
    fontWeight: "bold",
    color: "#000",
    marginTop: 4,
  },
  miniStatLabel: {
    fontSize: 12,
    color: "#666",
    marginTop: 2,
  },
  section: {
    marginTop: 8,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: "bold",
    marginBottom: 16,
    color: "#000",
  },
  emptyState: {
    alignItems: "center",
    padding: 32,
    backgroundColor: "#fff",
    borderRadius: 12,
  },
  emptyText: {
    fontSize: 16,
    fontWeight: "600",
    color: "#666",
    marginTop: 16,
  },
  emptySubtext: {
    fontSize: 14,
    color: "#999",
    marginTop: 8,
    textAlign: "center",
  },
  historyCard: {
    borderRadius: 12,
    padding: 16,
    marginBottom: 12,
  },
  historyHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
  },
  historyInfo: {
    flex: 1,
  },
  historyMedName: {
    fontSize: 16,
    fontWeight: "600",
    color: "#000",
    marginBottom: 4,
  },
  historyDate: {
    fontSize: 14,
    color: "#666",
  },
  historyTakenTime: {
    fontSize: 12,
    color: "#4CAF50",
    marginTop: 8,
    fontWeight: "500",
  },
  historyNotes: {
    fontSize: 14,
    color: "#666",
    marginTop: 8,
    fontStyle: "italic",
  },
});
