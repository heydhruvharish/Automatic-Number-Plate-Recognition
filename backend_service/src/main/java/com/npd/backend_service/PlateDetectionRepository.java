package com.npd.backend_service;

import org.jspecify.annotations.NonNull;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDateTime;
import java.time.LocalTime;
import java.util.List;

//- PlateDetection → Type of entity the repository manages.
// - Long → Type of the entity's primary key.
public interface PlateDetectionRepository extends JpaRepository<PlateDetection, Long> {

//    it checks whether a plate was detected at or after that time on that date.
//    If a matching record exists, it returns true; otherwise, false.
    boolean existsByNormalizedPlateNumberAndDetectionYearAndDetectionMonthAndDetectionDateAndDetectionTimeGreaterThanEqual(
            String normalizedPlateNumber,
            int detectionYear,
            int detectionMonth,
            int detectionDate,
            LocalTime cutoffTime
    );
    //BELOW EXPLANATION
//    Suppose the current time is 12:15 AM on 19 December.
//    want to check whether the same number plate was detected in the last 30 minutes.
//    That means need to check records from:
//        - 18 December, 11:45 PM onwards.
//        - 19 December, up to 12:15 AM.
//    Condition 1: Check records on 18 December
//    where time >= 11:45 PM
//            OR
//    Condition 2: Check records on 19 December
//    where time <= 12:15 AM

    //BASIC TERMINOLOGIES
//    1.detectionTime
//    This is the time fetched from DB
//    2.nowTime
//    This represents the current time where we check if the current detected vehicle can be inserted
//    or not
//    3.cutoffTime
//    This represents the starting time of checking window i.e now_time-30min (Eg)
//    For example, checking the last 30 minutes:
//This below function is only for midnight ,cuz after 12 day,month etc would change
    @Query("""
        SELECT COUNT(p.id) > 0
        FROM PlateDetection p
        WHERE p.normalizedPlateNumber = :plate
          AND (
            (p.detectionYear = :cYear 
             AND p.detectionMonth = :cMonth 
             AND p.detectionDate = :cDay 
             AND p.detectionTime >= :cutoffTime)
            OR
            (p.detectionYear = :nYear 
             AND p.detectionMonth = :nMonth
             AND p.detectionDate = :nDay 
             AND p.detectionTime <= :nowTime)
          )
     """)
    boolean existsAcrossMidnight(
            @Param("plate") String plate,    //Replace plate with the value stored in String plate
            @Param("cYear") int cYear,
            @Param("cMonth") int cMonth,
            @Param("cDay") int cDay,
            @Param("cutoffTime") LocalTime cutoffTime,
            @Param("nYear") int nYear,
            @Param("nMonth") int nMonth,
            @Param("nDay") int nDay,
            @Param("nowTime") LocalTime nowTime
    );


    default boolean existsRecently(String normalizedPlate, @NonNull LocalDateTime cutoff, @NonNull LocalDateTime now) {
        LocalTime cutoffTime = cutoff.toLocalTime().withNano(0);
        LocalTime nowTime = now.toLocalTime().withNano(0);

        //This compares only the dates, example 31th=31th
        //existsBy tells Spring Data JPA
        // to check whether at least one matching record exists in the database.
        if (cutoff.toLocalDate().equals(now.toLocalDate())) {
            return existsByNormalizedPlateNumberAndDetectionYearAndDetectionMonthAndDetectionDateAndDetectionTimeGreaterThanEqual(
                    normalizedPlate,
                    cutoff.getYear(),
                    cutoff.getMonthValue(),
                    cutoff.getDayOfMonth(),
                    cutoffTime
            );
        }

        return existsAcrossMidnight(
                normalizedPlate,
                cutoff.getYear(),
                cutoff.getMonthValue(),
                cutoff.getDayOfMonth(),
                cutoffTime,
                now.getYear(),
                now.getMonthValue(),
                now.getDayOfMonth(),
                nowTime
        );
        }

    @Query("""
            SELECT p FROM PlateDetection p
            ORDER BY p.detectionYear DESC,
                     p.detectionMonth DESC,
                     p.detectionDate DESC,
                     p.detectionTime DESC,
                     p.id DESC
            """)
    List<PlateDetection> findRecent(Pageable pageable);
    //    List<PlateDetection>	Return type – returns a list of PlateDetection objects
    //    findRecent	Method name
    //    Pageable pageable	Parameter – accepts pagination instructions
    //    Ends the method declaration
}

