"""
Monitoring Stack: CloudWatch dashboards, alarms, and AWS Budgets for cost tracking
"""

from aws_cdk import (
    Stack,
    Duration,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cw_actions,
    aws_sns as sns,
    aws_sns_subscriptions as subscriptions,
    aws_lambda as lambda_,
    aws_apigateway as apigw,
    aws_budgets as budgets,
)
from constructs import Construct
from typing import List


class MonitoringStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        api_gateway: apigw.RestApi,
        lambda_functions: List[lambda_.Function],
        **kwargs
    ) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # SNS Topic for Alarms
        self.alarm_topic = sns.Topic(
            self,
            "AlarmTopic",
            display_name="Rift Rewind Alarms",
        )

        # CloudWatch Dashboard
        dashboard = cloudwatch.Dashboard(
            self,
            "RiftRewindDashboard",
            dashboard_name="RiftRewind-Metrics",
        )

        # API Gateway Metrics
        dashboard.add_widgets(
            cloudwatch.GraphWidget(
                title="API Request Count",
                left=[
                    cloudwatch.Metric(
                        namespace="AWS/ApiGateway",
                        metric_name="Count",
                        dimensions_map={"ApiName": api_gateway.rest_api_name},
                        statistic="Sum",
                        period=Duration.minutes(5),
                    )
                ],
                width=12,
            ),
            cloudwatch.GraphWidget(
                title="API Latency",
                left=[
                    cloudwatch.Metric(
                        namespace="AWS/ApiGateway",
                        metric_name="Latency",
                        dimensions_map={"ApiName": api_gateway.rest_api_name},
                        statistic="Average",
                        period=Duration.minutes(5),
                    )
                ],
                width=12,
            ),
        )

        # Lambda Metrics
        for func in lambda_functions:
            # Duration metric
            duration_metric = func.metric_duration(
                statistic="Average",
                period=Duration.minutes(5),
            )

            # Error metric
            error_metric = func.metric_errors(
                statistic="Sum",
                period=Duration.minutes(5),
            )

            # Throttle metric
            throttle_metric = func.metric_throttles(
                statistic="Sum",
                period=Duration.minutes(5),
            )

            # Add to dashboard
            dashboard.add_widgets(
                cloudwatch.GraphWidget(
                    title=f"{func.function_name} Metrics",
                    left=[duration_metric, error_metric, throttle_metric],
                    width=12,
                )
            )

            # Create alarm for high error rate
            error_alarm = cloudwatch.Alarm(
                self,
                f"{func.function_name}ErrorAlarm",
                metric=error_metric,
                threshold=5,
                evaluation_periods=2,
                datapoints_to_alarm=2,
                comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
                treat_missing_data=cloudwatch.TreatMissingData.NOT_BREACHING,
                alarm_description=f"High error rate for {func.function_name}",
            )
            error_alarm.add_alarm_action(cw_actions.SnsAction(self.alarm_topic))

        # API Gateway Error Rate Alarm
        api_error_alarm = cloudwatch.Alarm(
            self,
            "ApiErrorRateAlarm",
            metric=cloudwatch.Metric(
                namespace="AWS/ApiGateway",
                metric_name="5XXError",
                dimensions_map={"ApiName": api_gateway.rest_api_name},
                statistic="Sum",
                period=Duration.minutes(5),
            ),
            threshold=10,
            evaluation_periods=2,
            comparison_operator=cloudwatch.ComparisonOperator.GREATER_THAN_THRESHOLD,
            alarm_description="High 5XX error rate on API Gateway",
        )
        api_error_alarm.add_alarm_action(cw_actions.SnsAction(self.alarm_topic))

        # AWS Budget for Cost Tracking
        # Alert when costs exceed $50
        budgets.CfnBudget(
            self,
            "MonthlyBudget",
            budget=budgets.CfnBudget.BudgetDataProperty(
                budget_name="RiftRewindMonthlyBudget",
                budget_type="COST",
                time_unit="MONTHLY",
                budget_limit=budgets.CfnBudget.SpendProperty(
                    amount=50.0,
                    unit="USD",
                ),
            ),
            notifications_with_subscribers=[
                budgets.CfnBudget.NotificationWithSubscribersProperty(
                    notification=budgets.CfnBudget.NotificationProperty(
                        comparison_operator="GREATER_THAN",
                        notification_type="ACTUAL",
                        threshold=80,
                        threshold_type="PERCENTAGE",
                    ),
                    subscribers=[
                        budgets.CfnBudget.SubscriberProperty(
                            subscription_type="SNS",
                            address=self.alarm_topic.topic_arn,
                        )
                    ],
                )
            ],
        )

