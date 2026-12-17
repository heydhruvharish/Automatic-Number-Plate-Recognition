package com.npd.backend_service;

import jakarta.persistence.*;

import java.time.LocalDateTime;
import java.time.LocalTime;

@Entity
@Table(
    indexes = @Index(
            name = "idx_norm_plate_datetime",
            columnList = "normalizedPlateNumber, detectionYear, detectionMonth, detectionDate, detectionTime"
    )
)
public class PlateDetection {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private long id;

    @Column(name = "originalPlateNumber", nullable = false, length = 50)
    private String originalPlateNumber;

    @Column(name = "normalizedPlateNumber", nullable = false, length = 50)
    private String normalizedPlateNumber;

    @Column(name = "detectionDate", nullable = false)
    private int detectionDate;

    @Column(name = "detectionMonth",nullable = false)
    private int detectionMonth;

    @Column(name = "detectionYear",nullable = false)
    private int detectionYear;

    @Column(name = "detectionTime",nullable = false)
    private LocalTime detectionTime;

//    is called by Hibernate when it retrieves a
//    record from MySQL database and converts it into a Java object.
    public PlateDetection() {}

    public PlateDetection(String originalPlateNumber, String normalizedPlateNumber, LocalDateTime timestamp) {
        this.originalPlateNumber = originalPlateNumber;
        this.normalizedPlateNumber = normalizedPlateNumber;
        this.detectionDate = timestamp.getDayOfMonth();
        this.detectionMonth = timestamp.getMonthValue();
        this.detectionYear = timestamp.getYear();
        this.detectionTime = timestamp.toLocalTime().withNano(0);
    }

    public long getId(){ return id; }

    public String getOriginalPlateNumber() {
        return originalPlateNumber;
    }
    public void setOriginalPlateNumber(String originalPlateNumber) {
        this.originalPlateNumber = originalPlateNumber;
    }

    public String getNormalizedPlateNumber() {
        return normalizedPlateNumber;
    }
    public void setNormalizedPlateNumber(String normalizedPlateNumber) {
        this.normalizedPlateNumber = normalizedPlateNumber;
    }

    public int getDetectionDate() {
        return detectionDate;
    }
    public void setDetectionDate(int detectionDate) {
        this.detectionDate = detectionDate;
    }

    public int getDetectionMonth() {
        return detectionMonth;
    }
    public void setDetectionMonth(int detectionMonth) {
        this.detectionMonth = detectionMonth;
    }

    public int getDetectionYear() {
        return detectionYear;
    }
    public void setDetectionYear(int detectionYear) {
        this.detectionYear = detectionYear;
    }

    public LocalTime getDetectionTime() {
        return detectionTime;
    }
    public void setDetectionTime(LocalTime detectionTime) {
        this.detectionTime = detectionTime;
    }
}
